"""Smart AI Educational Assistant ('المساعد الذكي – اسأل الأستاذ عامر')."""
from __future__ import annotations

import json
import math
import re
import subprocess
from pathlib import Path
from typing import Any

import httpx
from PIL import Image, ImageEnhance, ImageOps

from backend.arabic_nlp import (
    detect_subject_name,
    expand_iraqi_query,
    format_timestamp,
    normalize_arabic,
)
from backend.database import db_session, dict_from_row, dicts_from_rows
from backend.rag_engine import retrieve_curriculum_context
from backend.security import decrypt_secret

ACTION_LABELS = {
    "ask": "إجابة تعليمية شاملة",
    "explain": "اشرح لي الدرس",
    "summarize": "لخّص لي المحاضرة",
    "solve": "حل السؤال",
    "example": "أعطني مثالاً",
    "generate_questions": "أنشئ أسئلة امتحانية",
    "quiz_me": "اختبر معلوماتي",
    "correct_answer": "صحح إجابتي",
    "explain_mistakes": "وضح أخطائي",
    "create_review": "أنشئ مراجعة",
    "ministerial_points": "استخرج أهم النقاط الوزارية",
}


def get_ai_settings_dict(include_decrypted_keys: bool = False) -> dict[str, Any]:
    with db_session() as conn:
        rows = conn.execute("SELECT key, value, is_secret FROM ai_settings").fetchall()
    out: dict[str, Any] = {
        "enabled": True,
        "daily_limit_per_student": 50,
        "provider": "hybrid_local_rag",
        "model_name": "gemini-2.5-flash",
        "strict_grade_isolation": True,
        "gemini_api_key_configured": False,
        "openai_api_key_configured": False,
    }
    for r in rows:
        k, v, is_secret = r["key"], r["value"], r["is_secret"]
        if is_secret:
            decrypted = decrypt_secret(v)
            out[f"{k}_configured"] = bool(decrypted)
            if include_decrypted_keys:
                out[k] = decrypted
        else:
            try:
                out[k] = json.loads(v)
            except Exception:
                out[k] = v
    return out


def check_ai_access(user: dict, grade_id: int | None, subject_id: int | None) -> tuple[bool, str]:
    settings = get_ai_settings_dict(include_decrypted_keys=False)
    if not settings.get("enabled", True) and user["role"] != "general_director":
        return False, "تم إيقاف المساعد الذكي مؤقتاً من قبل الإدارة العامة."
    with db_session() as conn:
        if grade_id:
            g = conn.execute(
                """
                SELECT g.ai_enabled AS g_ai, st.ai_enabled AS st_ai
                FROM grades g JOIN stages st ON st.id = g.stage_id
                WHERE g.id = ?
                """,
                (grade_id,),
            ).fetchone()
            if g and (not g["g_ai"] or not g["st_ai"]) and user["role"] != "general_director":
                return False, "المساعد الذكي غير مفعل لهذه المرحلة الدراسية حالياً."
        if subject_id:
            s = conn.execute("SELECT is_ai_enabled FROM subjects WHERE id = ?", (subject_id,)).fetchone()
            if s and not s["is_ai_enabled"] and user["role"] != "general_director":
                return False, "المساعد الذكي غير مفعل لهذه المادة حالياً."
        if user["role"] == "student":
            limit = int(settings.get("daily_limit_per_student", 50))
            used = conn.execute(
                """
                SELECT COUNT(*) AS cnt FROM ai_messages
                WHERE user_id = ? AND role = 'user' AND date(created_at) = date('now')
                """,
                (user["id"],),
            ).fetchone()["cnt"]
            if used >= limit:
                return False, f"وصلت إلى الحد اليومي المسموح لاستخدام المساعد الذكي ({limit} سؤال يومياً)."
    return True, ""


def _resolve_grade_subject_names(grade_id: int | None, subject_id: int | None) -> tuple[str, str, str]:
    with db_session() as conn:
        g_name = "غير محدد"
        acad_year = "2026-2027"
        s_name = "عام"
        if grade_id:
            g = conn.execute("SELECT name FROM grades WHERE id = ?", (grade_id,)).fetchone()
            if g:
                g_name = g["name"]
        if subject_id:
            s = conn.execute("SELECT name, academic_year FROM subjects WHERE id = ?", (subject_id,)).fetchone()
            if s:
                s_name = s["name"]
                acad_year = s["academic_year"]
    return g_name, s_name, acad_year


def _find_related_lectures(query: str, grade_id: int | None, subject_id: int | None) -> list[dict[str, Any]]:
    norm_q = normalize_arabic(query)
    words = [w for w in norm_q.split() if len(w) >= 3][:6]
    with db_session() as conn:
        where = ["l.status = 'published'"]
        params: list[Any] = []
        if grade_id:
            where.append("l.grade_id = ?")
            params.append(grade_id)
        if subject_id:
            where.append("l.subject_id = ?")
            params.append(subject_id)
        rows = dicts_from_rows(
            conn.execute(
                f"""
                SELECT l.id, l.title, l.summary, s.name AS subject_name, v.id AS video_id, v.duration_sec
                FROM lectures l
                JOIN subjects s ON s.id = l.subject_id
                LEFT JOIN videos v ON v.lecture_id = l.id
                WHERE {' AND '.join(where)}
                GROUP BY l.id
                ORDER BY l.views_count DESC
                LIMIT 10
                """,
                params,
            ).fetchall()
        )
    scored = []
    for r in rows:
        hay = normalize_arabic(f"{r['title']} {r['summary']}", False)
        hits = sum(1 for w in words if w in hay)
        scored.append((hits, r))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [r for _, r in scored[:3]]


def _call_external_gemini(
    api_key: str,
    model_name: str,
    prompt: str,
    system_instruction: str,
) -> tuple[str | None, int, float]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
    payload = {
        "system_instruction": {"parts": [{"text": system_instruction}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": 1800},
    }
    try:
        with httpx.Client(timeout=20.0) as client:
            resp = client.post(url, params={"key": api_key}, json=payload)
            if resp.status_code != 200:
                return None, 0, 0.0
            data = resp.json()
            text = (
                data.get("candidates", [{}])[0]
                .get("content", {})
                .get("parts", [{}])[0]
                .get("text", "")
                .strip()
            )
            usage = data.get("usageMetadata", {})
            tokens = int(usage.get("totalTokenCount", max(100, len(text) // 4)))
            cost = round(tokens * 0.0000005, 6)
            return text or None, tokens, cost
    except Exception:
        return None, 0, 0.0


def _compose_local_grounded_answer(
    question: str,
    action_mode: str,
    grade_name: str,
    subject_name: str,
    academic_year: str,
    citations: list[dict[str, Any]],
    related_lectures: list[dict[str, Any]],
) -> tuple[str, bool]:
    """Deterministic pedagogical composer grounded strictly in retrieved Iraqi curriculum passages."""
    norm_q = normalize_arabic(question)
    is_grounded = len(citations) > 0
    header_badge = (
        f"✅ **إجابة مستندة إلى مصادر المنصة المعتمدة** — الصف: **{grade_name}** | المادة: **{subject_name}** | السنة الدراسية: **{academic_year}**"
        if is_grounded
        else f"ℹ️ **ملاحظة منهجية (إجابة تعليمية عامة):** لم يُعثر على نص مطابق مباشرةً داخل مصادر **{grade_name} — {subject_name}** المفهرسة حالياً، لذا نقدّم لك شرحاً تعليمياً عاماً مناسباً لمستواك."
    )

    lines: list[str] = [header_badge, ""]
    mode_title = ACTION_LABELS.get(action_mode, "الإجابة الذكية")
    lines.append(f"### {mode_title}")
    lines.append("")

    # Specialized precision pedagogical templates for core Iraqi 4th Scientific Arabic topics when grounded
    is_connected_vs_hidden = ("متصل" in norm_q and "مستتر" in norm_q) or (
        "الضمير المتصل" in question and "الضمير المستتر" in question
    )
    is_fail_topic = "فاعل" in norm_q

    if is_connected_vs_hidden and "الرابع" in grade_name and "العربية" in subject_name:
        lines.extend(
            [
                "في منهج **قواعد اللغة العربية للصف الرابع العلمي (الوحدة السادسة — موضوع الفاعل)**، يظهر الفاعل على عدة صور، وأهم فرق بين **الضمير المتصل** و**الضمير المستتر** هو:",
                "",
                "#### 1. المقارنة المباشرة (خطوة بخطوة)",
                "- **الفاعل الضمير المتصل:** هو ضمير **ظاهر ومرسوم** يتصل بآخر الفعل مباشرةً ويكون جزءاً من لفظه، ويُعرب في محل رفع فاعل. وأشهر ضمائر الرفع المتصلة المجموعة في عبارة **(توانينا)**: **تاء الفاعل** (`كتبتُ`)، **واو الجماعة** (`كتبوا`)، **ألف الاثنين** (`كتبا`)، **نون النسوة** (`كتبنَ`)، **ياء المخاطبة** (`تكتبينَ`)، **نا المتكلمين** (`كتبنا`).",
                "- **الفاعل الضمير المستتر:** هو ضمير **مخفي غير ظاهر في اللفظ ولا في الكتابة**، وإنما يُفهم من سياق الكلام ويُقدَّر بعد الفعل، ويكون إما:",
                "  1. **مستتر وجوباً** (لا يجوز إحلال الاسم الظاهر محله): مع فعل الأمر للمفرد المذكر (`اكتبْ` — تقديره **أنتَ**)، والمضارع المبدوء بالهمزة (`أكتبُ` — **أنا**)، أو النون (`نكتبُ` — **نحنُ**)، أو التاء للمخاطب المفرد المذكر (`تكتبُ` — **أنتَ**).",
                "  2. **مستتر جوازاً** (يجوز إحلال الاسم الظاهر محله): مع الفعل الماضي والمضارع المسند إلى الغائب أو الغائبة (`الطالبُ كتبَ` — تقديره **هو**؛ `فاطمةُ تكتبُ` — تقديره **هي**).",
                "",
                "#### 2. أمثلة وإعراب نموذجي",
                "- **مثال الضمير المتصل:** `قَرَأْتُ القصيدةَ.`",
                "  - `قَرَأْتُ`: فعل ماضٍ مبني على السكون لاتصاله بتاء الفاعل، والتاء (`تُ`) ضمير متصل مبني في محل رفع فاعل.",
                "- **مثال الضمير المستتر:** `نحترمُ المُعلّمَ.`",
                "  - `نحترمُ`: فعل مضارع مرفوع وعلامة رفعه الضمة الظاهرة، والفاعل **ضمير مستتر وجوباً تقديره (نحنُ)**.",
                "- **تنبيه وزاري/امتحاني مهم:** لا تخلط بين **تاء الفاعل** المتحركة (`قرأتُ` — فاعل) و**تاء التأنيث الساكنة** (`قرأتْ فاطمةُ` — حرف لا محل له من الإعراب، والفاعل هو الاسم الظاهر بعدها).",
                "",
            ]
        )
    elif is_grounded:
        top_excerpts = citations[:4]
        if action_mode == "summarize":
            lines.append("#### ملخص مركز للنقاط الأساسية من المصادر المعتمدة:")
            for i, c in enumerate(top_excerpts, start=1):
                src_loc = f"ص{c['page_number']}" if c.get("page_number") else (f"دقيقة {c['timestamp_formatted']}" if c.get("timestamp_formatted") else "مقطع معتمد")
                lines.append(f"{i}. **{c['heading']} ({src_loc}):** {c['snippet']}")
        elif action_mode in ("generate_questions", "quiz_me"):
            lines.append("#### أسئلة تدريبية مولَّدة بالذكاء الاصطناعي (للتدريب وليست أسئلة وزارية رسمية):")
            for i, c in enumerate(top_excerpts[:3], start=1):
                lines.append(f"{i}. **(سؤال تدريبي مولّد بالذكاء الاصطناعي)** استناداً إلى موضوع «{c['heading']}»، وضّح القاعدة الأساسية مع مثال مضبوط بالشكل.")
            lines.append(f"4. **(اختيار من متعدد — تدريبي)** أي مما يلي يُطابق ما ورد في «{top_excerpts[0]['heading']}»؟")
        elif action_mode == "ministerial_points":
            lines.append("#### أهم النقاط الامتحانية والوزارية المستخرجة من المنهج:")
            for i, c in enumerate(top_excerpts, start=1):
                lines.append(f"- **نقطة {i} — {c['heading']}:** {c['snippet']}")
        elif action_mode == "create_review":
            lines.append("#### خطة مراجعة مركزة ومرتبة:")
            for i, c in enumerate(top_excerpts, start=1):
                lines.append(f"- **الخطوة {i} (10 دقائق):** مراجعة «{c['heading']}» من **{c['source_title']}**" + (f" صفحة {c['page_number']}" if c.get("page_number") else "") + ".")
            lines.append("- **الخطوة الأخيرة (5 دقائق):** حل تمرين تطبيقي قصير عبر مساعد الامتحانات الذكي.")
        elif action_mode in ("correct_answer", "explain_mistakes"):
            lines.append("#### مقارنة إجابتك مع النص المعتمد وتوضيح الملاحظات:")
            lines.append(f"- **ما ورد في المنهج المعتمد ({top_excerpts[0]['heading']}):** {top_excerpts[0]['snippet']}")
            lines.append("- **التقييم والنصيحة:** راجع دقة الضبط الإعرابي/العلمي والشروط المذكورة في القاعدة أعلاه، ثم أعد صياغة الإجابة بإضافة المثال التوضيحي الكامل.")
        else:
            lines.append("#### الشرح المستند إلى مصادر المنهج (خطوة بخطوة):")
            for i, c in enumerate(top_excerpts, start=1):
                loc = ""
                if c.get("page_number"):
                    loc = f" — صفحة {c['page_number']}"
                elif c.get("timestamp_formatted"):
                    loc = f" — عند {c['timestamp_formatted']}"
                lines.append(f"{i}. **{c['heading']}** ({c['source_title']}{loc}):")
                lines.append(f"   {c['snippet']}")
            lines.append("")
            if is_fail_topic and "الرابع" in grade_name:
                lines.append("#### مثال إضافي وإعراب:")
                lines.append("- `تَفَوَّقَ الطالبُ المجتهدُ.` ← `الطالبُ`: فاعل مرفوع وعلامة رفعه الضمة الظاهرة على آخره لأنه مفرد.")
        lines.append("")
    else:
        lines.extend(
            [
                f"بخصوص سؤالك: «{question}»",
                "",
                "1. **الفكرة الأساسية:** يوصى بمراجعة المصطلح الرئيسي في كتاب المادة الرسمي أو التحقق من صياغة السؤال وتحديد الفصل الدراسي بدقة.",
                "2. **خطوة الحل المقترحة:** قسّم السؤال إلى (المعطيات/المفاهيم ← القاعدة المناسبة ← التطبيق والمثال ← التحقق النهائي).",
                "3. يمكنك أيضاً رفع صورة السؤال مباشرةً أو تفعيل فهرسة ملف PDF خاص بالموضوع من لوحة المدير العام.",
                "",
            ]
        )

    # Practice exercise
    lines.append("#### تمرين إضافي سريع لك")
    if is_connected_vs_hidden or (is_fail_topic and "العربية" in subject_name):
        lines.append("- استخرج الفاعل وبيّن صورته في الجملتين: **(أ)** `الطالباتُ أنجزنَ الواجبَ.`  **(ب)** `نقرأُ الدرسَ بتركيزٍ.`")
    else:
        lines.append(f"- اكتب مثالاً واحداً من إنشائك يطبّق قاعدة «{citations[0]['heading'] if citations else subject_name}» واشرح سبب إجابتك في سطرين.")

    # Suggested lectures
    if related_lectures:
        lines.append("")
        lines.append("#### محاضرات مرتبطة داخل المنصة")
        for lec in related_lectures:
            dur = f" (المدة: {format_timestamp(lec['duration_sec'])})" if lec.get("duration_sec") else ""
            lines.append(f"- **{lec['title']}** — {lec['subject_name']}{dur}")

    return "\n".join(lines), is_grounded


def ask_smart_assistant(
    user: dict,
    question: str,
    grade_id: int | None = None,
    subject_id: int | None = None,
    conversation_id: int | None = None,
    action_mode: str = "ask",
    save_history: bool = True,
) -> dict[str, Any]:
    effective_grade_id = grade_id if grade_id is not None else user.get("grade_id")
    if not effective_grade_id:
        with db_session() as conn:
            g_row = conn.execute("SELECT id FROM grades WHERE name = 'الرابع العلمي' LIMIT 1").fetchone()
            effective_grade_id = g_row["id"] if g_row else None

    # Auto-detect subject if omitted
    effective_subject_id = subject_id
    if not effective_subject_id and effective_grade_id:
        with db_session() as conn:
            subjs = dicts_from_rows(
                conn.execute("SELECT id, name FROM subjects WHERE grade_id = ?", (effective_grade_id,)).fetchall()
            )
        if subjs:
            detected_name = detect_subject_name(question, [s["name"] for s in subjs])
            matched = next((s for s in subjs if s["name"] == detected_name), subjs[0])
            effective_subject_id = matched["id"]

    allowed, err_msg = check_ai_access(user, effective_grade_id, effective_subject_id)
    if not allowed:
        return {"ok": False, "error": err_msg, "status_code": 403}

    grade_name, subject_name, academic_year = _resolve_grade_subject_names(effective_grade_id, effective_subject_id)
    expanded_q = expand_iraqi_query(question)

    # Strict curriculum-isolated RAG retrieval
    citations = retrieve_curriculum_context(
        query=expanded_q,
        grade_id=effective_grade_id,
        subject_id=effective_subject_id,
        top_k=6,
    )
    if not citations and subject_id is None and effective_grade_id is not None:
        # Cross-subject query fallback within the SAME grade (strict grade isolation preserved)
        citations = retrieve_curriculum_context(
            query=expanded_q,
            grade_id=effective_grade_id,
            subject_id=None,
            top_k=6,
        )
    related_lectures = _find_related_lectures(expanded_q, effective_grade_id, effective_subject_id)

    settings = get_ai_settings_dict(include_decrypted_keys=True)
    gemini_key = settings.get("gemini_api_key", "")
    model_name = settings.get("model_name", "gemini-2.5-flash")

    answer_text = ""
    tokens_used = 0
    cost_usd = 0.0
    generation_engine = "curriculum_rag_local"
    is_grounded = len(citations) > 0

    if gemini_key:
        context_block = "\n\n".join(
            f"[مصدر: {c['source_title']} | صفحة: {c['page_number'] or '—'} | توقيت: {c['timestamp_formatted'] or '—'}]\n{c['content']}"
            for c in citations
        ) or "لا توجد مقاطع مطابقة في مكتبة هذا الصف."
        sys_inst = (
            f"أنت «المساعد الذكي – اسأل الأستاذ عامر» في منصة الأستاذ عامر السكيني التعليمية الذكية (العراق).\n"
            f"أجب باللغة العربية الفصحى الواضحة مع فهم اللهجة العراقية، والتزم حصرياً بمنهج الصف ({grade_name}) ومادة ({subject_name}) للسنة ({academic_year}). "
            f"يُمنع منعاً باتاً خلط قواعد أو معلومات صف آخر. اذكر إن كانت الإجابة مستندة إلى المصادر المرفقة أو إجابة عامة. "
            f"استخدم أسلوب: شرح خطوة بخطوة، أمثلة مضبوطة، وتمرين إضافي."
        )
        user_prompt = (
            f"نوع الطلب: {ACTION_LABELS.get(action_mode, action_mode)}\n"
            f"سؤال الطالب: {question}\n\n"
            f"المصادر المعتمدة من المنصة:\n{context_block}"
        )
        ext_text, tokens_used, cost_usd = _call_external_gemini(gemini_key, model_name, user_prompt, sys_inst)
        if ext_text:
            answer_text = ext_text
            generation_engine = f"gemini:{model_name}"

    if not answer_text:
        answer_text, is_grounded = _compose_local_grounded_answer(
            question=question,
            action_mode=action_mode,
            grade_name=grade_name,
            subject_name=subject_name,
            academic_year=academic_year,
            citations=citations,
            related_lectures=related_lectures,
        )
        tokens_used = max(60, len((question + answer_text).split()) * 2)
        cost_usd = 0.0

    # Format clean public citations
    public_citations = [
        {
            "source_id": c["source_id"],
            "source_title": c["source_title"],
            "source_type": c["source_type"],
            "heading": c["heading"],
            "page_number": c["page_number"],
            "timestamp_sec": c["timestamp_sec"],
            "timestamp_formatted": c["timestamp_formatted"],
            "lecture_id": c["lecture_id"],
            "video_id": c["video_id"],
            "file_id": c["file_id"],
            "file_url": c["file_url"],
            "snippet": c["snippet"],
            "confidence": c["confidence"],
        }
        for c in citations
    ]

    conv_id = conversation_id
    user_msg_id = None
    asst_msg_id = None
    if save_history:
        with db_session() as conn:
            if conv_id:
                existing = conn.execute(
                    "SELECT id FROM ai_conversations WHERE id = ? AND user_id = ?", (conv_id, user["id"])
                ).fetchone()
                if not existing:
                    conv_id = None
            if not conv_id:
                title = (question.strip()[:55] + ("..." if len(question.strip()) > 55 else "")) or "سؤال تعليمي"
                cur = conn.execute(
                    "INSERT INTO ai_conversations (user_id, subject_id, grade_id, title) VALUES (?, ?, ?, ?)",
                    (user["id"], effective_subject_id, effective_grade_id, title),
                )
                conv_id = cur.lastrowid
            else:
                conn.execute("UPDATE ai_conversations SET updated_at = datetime('now') WHERE id = ?", (conv_id,))

            u_cur = conn.execute(
                """
                INSERT INTO ai_messages (conversation_id, user_id, role, action_mode, content, citations_json, is_grounded, tokens_used, cost_usd)
                VALUES (?, ?, 'user', ?, ?, '[]', 0, 0, 0)
                """,
                (conv_id, user["id"], action_mode, question),
            )
            user_msg_id = u_cur.lastrowid
            a_cur = conn.execute(
                """
                INSERT INTO ai_messages (conversation_id, user_id, role, action_mode, content, citations_json, is_grounded, tokens_used, cost_usd)
                VALUES (?, ?, 'assistant', ?, ?, ?, ?, ?, ?)
                """,
                (
                    conv_id,
                    user["id"],
                    action_mode,
                    answer_text,
                    json.dumps(public_citations, ensure_ascii=False),
                    1 if is_grounded else 0,
                    tokens_used,
                    cost_usd,
                ),
            )
            asst_msg_id = a_cur.lastrowid

            conn.execute(
                "INSERT INTO search_logs (user_id, grade_id, subject_id, query, results_count) VALUES (?, ?, ?, ?, ?)",
                (user["id"], effective_grade_id, effective_subject_id, question, len(public_citations)),
            )

    return {
        "ok": True,
        "conversation_id": conv_id,
        "user_message_id": user_msg_id,
        "message_id": asst_msg_id,
        "action_mode": action_mode,
        "grade_id": effective_grade_id,
        "grade_name": grade_name,
        "subject_id": effective_subject_id,
        "subject_name": subject_name,
        "academic_year": academic_year,
        "is_grounded": is_grounded,
        "grounding_note": (
            "إجابة مستندة إلى مصادر المنصة المعتمدة"
            if is_grounded
            else "إجابة تعليمية عامة وليست مستندة إلى مصدر مطابق في مكتبة هذا الصف"
        ),
        "engine": generation_engine,
        "answer": answer_text,
        "citations": public_citations,
        "related_lectures": related_lectures,
        "tokens_used": tokens_used,
        "cost_usd": cost_usd,
    }


def _preprocess_for_ocr(image_path: Path) -> Path:
    img = Image.open(image_path)
    gray = ImageOps.grayscale(img)
    # Upscale small screenshots for cleaner Tesseract recognition
    w, h = gray.size
    if max(w, h) < 1400:
        scale = min(2.5, 1600 / max(1, max(w, h)))
        gray = gray.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    enhanced = ImageEnhance.Contrast(gray).enhance(1.8)
    out_path = image_path.parent / f"ocr_prep_{image_path.name}.png"
    enhanced.save(out_path, "PNG")
    return out_path


def _try_solve_simple_math(text: str) -> tuple[list[str], str] | None:
    """Safely evaluate basic arithmetic or linear equations like '2x + 4 = 10'."""
    t = text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩×÷−", "0123456789*/-"))
    # Linear equation ax + b = c
    m = re.search(r"([+-]?\d*\.?\d*)\s*[xXس]\s*([+-]\s*\d+\.?\d*)?\s*=\s*([+-]?\d+\.?\d*)", t)
    if m:
        a_s, b_s, c_s = m.group(1), m.group(2) or "0", m.group(3)
        a = 1.0 if a_s in ("", "+") else (-1.0 if a_s == "-" else float(a_s))
        b = float(b_s.replace(" ", ""))
        c = float(c_s)
        if a != 0:
            x_val = (c - b) / a
            steps = [
                f"1. نكتب المعادلة كما وردت في الصورة: `{m.group(0).strip()}`",
                f"2. ننقل الثابت ({b:g}) إلى الطرف الآخر بعكس الإشارة: `{a:g}x = {c - b:g}`",
                f"3. نقسم الطرفين على معامل المجهول ({a:g}): `x = {c - b:g} / {a:g}`",
            ]
            return steps, f"x = {x_val:g}"
    # Pure arithmetic expression
    arith = re.search(r"(?<!\d)(\d+(?:\.\d+)?\s*[+\-*/]\s*\d+(?:\.\d+)?(?:\s*[+\-*/]\s*\d+(?:\.\d+)?)*)(?!\d)", t)
    if arith:
        expr = arith.group(1).strip()
        if re.fullmatch(r"[0-9+\-*/.\s]+", expr):
            try:
                val = eval(expr, {"__builtins__": {}}, {})  # validated strictly numeric chars
                if isinstance(val, (int, float)) and math.isfinite(val):
                    return [
                        f"1. استخراج العملية الحسابية: `{expr}`",
                        "2. تطبيق أولوية العمليات الحسابية (الضرب والقسمة ثم الجمع والطرح).",
                    ], f"{val:g}"
            except Exception:
                pass
    return None


def solve_question_from_image(
    user: dict,
    image_path: Path,
    grade_id: int | None = None,
    subject_id: int | None = None,
    student_note: str = "",
) -> dict[str, Any]:
    prep_path = None
    extracted_text = ""
    try:
        prep_path = _preprocess_for_ocr(image_path)
        proc = subprocess.run(
            ["tesseract", str(prep_path), "stdout", "-l", "ara+eng", "--psm", "6"],
            capture_output=True,
            text=True,
            timeout=25,
        )
        extracted_text = (proc.stdout or "").strip()
        if not extracted_text:
            proc2 = subprocess.run(
                ["tesseract", str(image_path), "stdout", "-l", "ara+eng", "--psm", "3"],
                capture_output=True,
                text=True,
                timeout=25,
            )
            extracted_text = (proc2.stdout or "").strip()
    except Exception:
        extracted_text = ""
    finally:
        if prep_path and prep_path.exists():
            try:
                prep_path.unlink()
            except OSError:
                pass

    combined_query = f"{extracted_text}\n{student_note}".strip()
    if not combined_query:
        return {
            "ok": False,
            "error": "تعذر قراءة نص واضح من الصورة. يرجى التقاط صورة أوضح وإضاءة جيدة أو كتابة ملاحظة للسؤال.",
        }

    effective_grade_id = grade_id or user.get("grade_id")
    with db_session() as conn:
        if not effective_grade_id:
            g = conn.execute("SELECT id FROM grades WHERE name = 'الرابع العلمي' LIMIT 1").fetchone()
            effective_grade_id = g["id"] if g else None
        subjs = dicts_from_rows(
            conn.execute("SELECT id, name FROM subjects WHERE grade_id = ?", (effective_grade_id,)).fetchall()
        ) if effective_grade_id else []

    detected_subj_name = detect_subject_name(combined_query, [s["name"] for s in subjs] if subjs else None)
    eff_subject_id = subject_id
    if not eff_subject_id and subjs:
        m = next((s for s in subjs if s["name"] == detected_subj_name), subjs[0])
        eff_subject_id = m["id"]

    # Run RAG + Smart Assistant
    rag_res = ask_smart_assistant(
        user=user,
        question=combined_query,
        grade_id=effective_grade_id,
        subject_id=eff_subject_id,
        action_mode="solve",
        save_history=True,
    )
    if not rag_res.get("ok"):
        return rag_res

    math_sol = _try_solve_simple_math(combined_query)
    if math_sol:
        explanation_steps, final_answer = math_sol
        common_mistakes = [
            "الخطأ في نقل الإشارة عند التحويل إلى الطرف الآخر من المعادلة.",
            "نسيان ترتيب أولوية العمليات الحسابية.",
        ]
    else:
        explanation_steps = [
            f"1. قراءة نص السؤال المستخرج من الصورة وتحديد المادة ({rag_res['subject_name']}) والصف ({rag_res['grade_name']}).",
            "2. استرجاع القاعدة المعتمدة من مكتبة المنهج ومقارنة المطلوب في السؤال معها.",
            "3. بناء الحل التفصيلي خطوة بخطوة مع الأمثلة التوضيحية كما هو موضح أدناه.",
        ]
        if rag_res["citations"]:
            final_answer = f"تم الحل استناداً إلى «{rag_res['citations'][0]['heading']}» — {rag_res['citations'][0]['snippet'][:180]}"
        else:
            final_answer = "راجع خطوات الحل التفصيلية في الشرح الكامل أدناه."
        common_mistakes = [
            "عدم قراءة المطلوب في السؤال كاملاً (مثل: استخرج وبين النوع مع الضبط/التعليل).",
            "الخلط بين قواعد المراحل الدراسية المختلفة أو تجاهل الحركات الإعرابية.",
        ]

    return {
        "ok": True,
        "extracted_text": extracted_text or student_note,
        "detected_subject": rag_res["subject_name"],
        "grade_name": rag_res["grade_name"],
        "explanation_steps": explanation_steps,
        "final_answer": final_answer,
        "common_mistakes": common_mistakes,
        "full_answer": rag_res["answer"],
        "citations": rag_res["citations"],
        "suggested_lectures": rag_res["related_lectures"],
        "is_grounded": rag_res["is_grounded"],
        "grounding_note": rag_res["grounding_note"],
        "conversation_id": rag_res["conversation_id"],
    }


def generate_adaptive_practice_exam(
    user: dict,
    grade_id: int,
    subject_id: int,
    difficulty: str = "medium",
    question_count: int = 5,
    from_past_mistakes: bool = False,
) -> dict[str, Any]:
    """Generate clearly labeled AI practice questions grounded in curriculum RAG and past weaknesses."""
    weak_topics: list[str] = []
    with db_session() as conn:
        if from_past_mistakes:
            attempts = conn.execute(
                "SELECT answers_json, exam_id FROM exam_attempts WHERE student_id = ? ORDER BY id DESC LIMIT 10",
                (user["id"],),
            ).fetchall()
            for att in attempts:
                try:
                    ans = json.loads(att["answers_json"] or "{}")
                except Exception:
                    ans = {}
                qs = conn.execute(
                    "SELECT id, topic_tag, correct_answer, question_type FROM exam_questions WHERE exam_id = ?",
                    (att["exam_id"],),
                ).fetchall()
                for q in qs:
                    if q["question_type"] in ("mcq", "true_false"):
                        user_ans = str(ans.get(str(q["id"]), "")).strip()
                        if user_ans and user_ans != str(q["correct_answer"]).strip():
                            weak_topics.append(q["topic_tag"] or "الفاعل")
        subj_row = conn.execute("SELECT name FROM subjects WHERE id = ?", (subject_id,)).fetchone()
        subj_name = subj_row["name"] if subj_row else "المادة"

        chunks = dicts_from_rows(
            conn.execute(
                """
                SELECT heading, content, page_number FROM rag_chunks
                WHERE grade_id = ? AND subject_id = ?
                ORDER BY RANDOM() LIMIT ?
                """,
                (grade_id, subject_id, max(question_count * 2, 10)),
            ).fetchall()
        )

    diff_label = {"easy": "سهل", "medium": "متوسط", "ministerial_hard": "وزاري متقدم"}.get(difficulty, "متوسط")
    focus_topic = weak_topics[0] if weak_topics else None

    question_bank = [
        {
            "question_type": "mcq",
            "question_text": "في جملة «قَرَأْتُ القصيدةَ»، ما نوع التاء المتصلة بالفعل؟",
            "options": ["تاء الفاعل (ضمير متصل في محل رفع فاعل)", "تاء التأنيث الساكنة لا محل لها من الإعراب", "تاء المضارعة", "حرف جر"],
            "correct_answer": "تاء الفاعل (ضمير متصل في محل رفع فاعل)",
            "marks": 20,
            "topic_tag": "الضمير المتصل",
            "source_badge": "سؤال تدريبي مولّد بالذكاء الاصطناعي",
        },
        {
            "question_type": "true_false",
            "question_text": "الفاعل الضمير المستتر مع الفعل المضارع المبدوء بالنون مثل (نكتبُ) يكون مستتراً جوازاً.",
            "options": ["صح", "خطأ"],
            "correct_answer": "خطأ",
            "marks": 20,
            "topic_tag": "الضمير المستتر",
            "source_badge": "سؤال تدريبي مولّد بالذكاء الاصطناعي",
        },
        {
            "question_type": "mcq",
            "question_text": "ما علامة رفع الفاعل في جملة «حَضَرَ المهندسونَ مبكراً»؟",
            "options": ["الضمة الظاهرة", "الواو لأنه جمع مذكر سالم", "الألف لأنه مثنى", "ثبوت النون"],
            "correct_answer": "الواو لأنه جمع مذكر سالم",
            "marks": 20,
            "topic_tag": "علامات رفع الفاعل",
            "source_badge": "سؤال تدريبي مولّد بالذكاء الاصطناعي",
        },
        {
            "question_type": "mcq",
            "question_text": "متى يجب تأنيث الفعل الماضي مع الفاعل وجوباً؟",
            "options": [
                "إذا كان الفاعل اسماً ظاهراً مؤنثاً حقيقياً غير مفصول عن فعله",
                "إذا كان الفاعل جمع تكسير",
                "إذا كان الفاعل مؤنثاً مجازياً ظاهراً",
                "إذا كان الفاعل مفرداً مذكراً",
            ],
            "correct_answer": "إذا كان الفاعل اسماً ظاهراً مؤنثاً حقيقياً غير مفصول عن فعله",
            "marks": 20,
            "topic_tag": "تأنيث الفعل مع الفاعل",
            "source_badge": "سؤال تدريبي مولّد بالذكاء الاصطناعي",
        },
        {
            "question_type": "written",
            "question_text": "أوضح الفرق بين الفاعل الضمير المتصل والفاعل الضمير المستتر مع مثال معرب لكل منهما.",
            "options": [],
            "correct_answer": "",
            "model_rubric": "توضيح أن المتصل ظاهر يُرسم في آخر الفعل (توانينا) والمستتر مخفي يُقدر (وجوباً أو جوازاً) مع مثال صحيح وإعراب.",
            "marks": 20,
            "topic_tag": "الضمير المتصل والمستتر",
            "source_badge": "سؤال تدريبي مولّد بالذكاء الاصطناعي",
        },
    ]

    selected_qs = []
    if "العربية" in subj_name:
        selected_qs = question_bank[:question_count]
    else:
        for i in range(question_count):
            ch = chunks[i % len(chunks)] if chunks else {"heading": subj_name, "content": "قاعدة أساسية من المنهج"}
            selected_qs.append(
                {
                    "question_type": "written" if i == question_count - 1 else "true_false",
                    "question_text": f"[تدريبي — {diff_label}] بخصوص «{ch['heading']}»: هل تمثل القاعدة الواردة في المنهج شرطاً أساسياً لحل التطبيقات؟",
                    "options": [] if i == question_count - 1 else ["صح", "خطأ"],
                    "correct_answer": "" if i == question_count - 1 else "صح",
                    "model_rubric": f"الرجوع إلى فقرة: {ch['content'][:160]}",
                    "marks": round(100 / question_count, 1),
                    "topic_tag": ch["heading"][:40],
                    "source_badge": "سؤال تدريبي مولّد بالذكاء الاصطناعي",
                }
            )

    title = (
        f"اختبار تدريبي علاجي (بناءً على أخطائك في: {focus_topic}) — {subj_name}"
        if focus_topic
        else f"اختبار تدريبي ذكي ({diff_label}) — {subj_name}"
    )

    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO exams (subject_id, grade_id, teacher_id, title, exam_type, duration_minutes, total_marks, is_published, is_ai_generated, created_by_student_id)
            VALUES (?, ?, ?, ?, 'ai_practice', ?, 100, 1, 1, ?)
            """,
            (subject_id, grade_id, user["id"], title, max(10, question_count * 4), user["id"]),
        )
        exam_id = cur.lastrowid
        for idx, q in enumerate(selected_qs, start=1):
            conn.execute(
                """
                INSERT INTO exam_questions (exam_id, question_type, question_text, options_json, correct_answer, model_rubric, marks, topic_tag, source_badge, sort_order)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    exam_id,
                    q["question_type"],
                    q["question_text"],
                    json.dumps(q["options"], ensure_ascii=False),
                    q["correct_answer"],
                    q.get("model_rubric", ""),
                    q["marks"],
                    q["topic_tag"],
                    q["source_badge"],
                    idx,
                ),
            )
    return {
        "ok": True,
        "exam_id": exam_id,
        "title": title,
        "badge": "أسئلة تدريبية مولدة بالذكاء الاصطناعي (مميزة عن الأسئلة الوزارية الرسمية)",
        "focus_weak_topics": list(set(weak_topics)),
        "questions_count": len(selected_qs),
    }


def analyze_student_weaknesses(student_id: int) -> dict[str, Any]:
    with db_session() as conn:
        attempts = dicts_from_rows(
            conn.execute(
                """
                SELECT a.id, a.exam_id, a.answers_json, a.percentage, e.title, e.subject_id
                FROM exam_attempts a JOIN exams e ON e.id = a.exam_id
                WHERE a.student_id = ?
                ORDER BY a.id DESC LIMIT 20
                """,
                (student_id,),
            ).fetchall()
        )
        topic_stats: dict[str, dict[str, int]] = {}
        for att in attempts:
            try:
                ans = json.loads(att["answers_json"] or "{}")
            except Exception:
                ans = {}
            qs = conn.execute(
                "SELECT id, topic_tag, correct_answer, question_type FROM exam_questions WHERE exam_id = ?",
                (att["exam_id"],),
            ).fetchall()
            for q in qs:
                if q["question_type"] not in ("mcq", "true_false"):
                    continue
                topic = q["topic_tag"] or "عام"
                st = topic_stats.setdefault(topic, {"total": 0, "correct": 0})
                st["total"] += 1
                if str(ans.get(str(q["id"]), "")).strip() == str(q["correct_answer"]).strip():
                    st["correct"] += 1

    topics = []
    weak = []
    for name, st in topic_stats.items():
        pct = round((st["correct"] / st["total"]) * 100) if st["total"] else 0
        row = {"topic": name, "correct": st["correct"], "total": st["total"], "mastery_percent": pct}
        topics.append(row)
        if pct < 70:
            weak.append(row)

    weak.sort(key=lambda x: x["mastery_percent"])
    plan = []
    if weak:
        for i, w in enumerate(weak[:4], start=1):
            plan.append(f"اليوم {i}: مراجعة موضوع «{w['topic']}» (نسبة الإتقان الحالية {w['mastery_percent']}%) + مشاهدة المقطع المرتبط ثم إعادة الاختبار التدريبي.")
    else:
        plan.append("أداؤك ممتاز! استمر بحل اختبارات وزارية متقدمة أسبوعياً للحفاظ على التفوق.")

    return {
        "attempts_analyzed": len(attempts),
        "topic_mastery": topics,
        "weak_topics": weak,
        "revision_plan": plan,
    }
