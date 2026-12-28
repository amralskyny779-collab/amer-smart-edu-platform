"""Universal smart search, RAG AI Assistant ('اسأل الأستاذ عامر'), OCR image solver, smart exam assistant, and AI Admin control."""
from __future__ import annotations

import json
import secrets
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel

from backend.ai_assistant import (
    ACTION_LABELS,
    analyze_student_weaknesses,
    ask_smart_assistant,
    generate_adaptive_practice_exam,
    get_ai_settings_dict,
    solve_question_from_image,
)
from backend.arabic_nlp import expand_iraqi_query, format_timestamp, normalize_arabic
from backend.config import DEFAULT_ACADEMIC_YEAR, IMAGES_DIR, PDFS_DIR
from backend.database import db_session, dicts_from_rows
from backend.rag_engine import (
    clear_source_chunks,
    index_pdf_file,
    index_text_source,
    retrieve_curriculum_context,
)
from backend.security import encrypt_secret, get_current_user, get_optional_user, mask_secret, require_roles

router = APIRouter(prefix="/api", tags=["AI & Smart Search"])


class AIAskIn(BaseModel):
    question: str
    grade_id: int | None = None
    subject_id: int | None = None
    conversation_id: int | None = None
    action_mode: str = "ask"


class SmartExamGenIn(BaseModel):
    grade_id: int
    subject_id: int
    difficulty: str = "medium"
    question_count: int = 5
    from_past_mistakes: bool = False


class AISettingsUpdateIn(BaseModel):
    enabled: bool | None = None
    daily_limit_per_student: int | None = None
    model_name: str | None = None
    strict_grade_isolation: bool | None = None
    gemini_api_key: str | None = None
    openai_api_key: str | None = None


class StageSubjectAIToggleIn(BaseModel):
    entity_type: str  # stage | grade | subject
    entity_id: int
    ai_enabled: int


@router.get("/search/universal")
def universal_search(
    q: str = Query(..., min_length=1),
    grade_id: int | None = Query(default=None),
    subject_id: int | None = Query(default=None),
    actor: dict | None = Depends(get_optional_user),
):
    eff_grade = grade_id if grade_id is not None else (actor.get("grade_id") if actor and actor.get("role") == "student" else None)
    expanded = expand_iraqi_query(q)
    norm_q = normalize_arabic(expanded)
    tokens = [t for t in norm_q.split() if len(t) >= 2]
    like_toks = tokens[:4] if tokens else [norm_q]

    with db_session() as conn:
        # Lectures
        lec_where = ["l.status = 'published'"]
        lec_params: list[Any] = []
        if eff_grade:
            lec_where.append("l.grade_id = ?")
            lec_params.append(eff_grade)
        if subject_id:
            lec_where.append("l.subject_id = ?")
            lec_params.append(subject_id)
        lectures_raw = dicts_from_rows(
            conn.execute(
                f"""
                SELECT l.id, l.title, l.summary, l.grade_id, l.subject_id, s.name AS subject_name, g.name AS grade_name,
                       v.id AS video_id, v.duration_sec
                FROM lectures l
                LEFT JOIN subjects s ON s.id = l.subject_id
                LEFT JOIN grades g ON g.id = l.grade_id
                LEFT JOIN videos v ON v.lecture_id = l.id
                WHERE {' AND '.join(lec_where)}
                GROUP BY l.id
                """,
                lec_params,
            ).fetchall()
        )
        lecture_hits = []
        for lr in lectures_raw:
            hay = normalize_arabic(f"{lr['title']} {lr['summary']} {lr['subject_name']}", False)
            if any(t in hay for t in like_toks):
                lecture_hits.append(lr)

        # Video transcript timestamps
        vt_where = ["1=1"]
        vt_params: list[Any] = []
        if eff_grade:
            vt_where.append("l.grade_id = ?")
            vt_params.append(eff_grade)
        if subject_id:
            vt_where.append("l.subject_id = ?")
            vt_params.append(subject_id)
        vts_raw = dicts_from_rows(
            conn.execute(
                f"""
                SELECT vt.*, l.title AS lecture_title, s.name AS subject_name
                FROM video_transcripts vt
                JOIN lectures l ON l.id = vt.lecture_id
                LEFT JOIN subjects s ON s.id = l.subject_id
                WHERE {' AND '.join(vt_where)}
                """,
                vt_params,
            ).fetchall()
        )
        video_hits = []
        for vr in vts_raw:
            hay = normalize_arabic(f"{vr['chapter_title']} {vr['transcript_text']}", False)
            score = sum(1 for t in like_toks if t in hay)
            if score > 0:
                video_hits.append({
                    "video_id": vr["video_id"],
                    "lecture_id": vr["lecture_id"],
                    "lecture_title": vr["lecture_title"],
                    "subject_name": vr["subject_name"],
                    "chapter_title": vr["chapter_title"],
                    "start_sec": vr["start_sec"],
                    "timestamp_formatted": format_timestamp(vr["start_sec"]),
                    "snippet": vr["transcript_text"][:220],
                    "_score": score,
                })
        video_hits.sort(key=lambda x: x["_score"], reverse=True)
        for vh in video_hits:
            vh.pop("_score", None)

        # Exams & ministerial questions
        ex_where = ["e.is_published = 1"]
        ex_params: list[Any] = []
        if eff_grade:
            ex_where.append("e.grade_id = ?")
            ex_params.append(eff_grade)
        exams_raw = dicts_from_rows(
            conn.execute(
                f"""
                SELECT eq.id AS question_id, eq.question_text, eq.topic_tag, eq.source_badge,
                       e.id AS exam_id, e.title AS exam_title, e.exam_type, s.name AS subject_name
                FROM exam_questions eq
                JOIN exams e ON e.id = eq.exam_id
                LEFT JOIN subjects s ON s.id = e.subject_id
                WHERE {' AND '.join(ex_where)}
                """,
                ex_params,
            ).fetchall()
        )
        exam_hits = [
            er for er in exams_raw
            if any(t in normalize_arabic(f"{er['question_text']} {er['topic_tag']} {er['exam_title']}", False) for t in like_toks)
        ][:10]

        # Files / PDFs / Books
        f_where = ["1=1"]
        f_params: list[Any] = []
        if eff_grade:
            f_where.append("f.grade_id = ?")
            f_params.append(eff_grade)
        files_raw = dicts_from_rows(
            conn.execute(
                f"SELECT f.*, s.name AS subject_name FROM files f LEFT JOIN subjects s ON s.id = f.subject_id WHERE {' AND '.join(f_where)}",
                f_params,
            ).fetchall()
        )
        file_hits = [fr for fr in files_raw if any(t in normalize_arabic(f"{fr['title']} {fr['subject_name']}", False) for t in like_toks)]

        # RAG semantic passages (includes all 163 pages of PDFs + curriculum notes)
        rag_hits = retrieve_curriculum_context(expanded, grade_id=eff_grade, subject_id=subject_id, top_k=8)

        total = len(lecture_hits) + len(video_hits) + len(exam_hits) + len(file_hits) + len(rag_hits)
        conn.execute(
            "INSERT INTO search_logs (user_id, grade_id, subject_id, query, results_count) VALUES (?, ?, ?, ?, ?)",
            (actor["id"] if actor else None, eff_grade, subject_id, q, total),
        )

    return {
        "ok": True,
        "query": q,
        "expanded_query": expanded,
        "grade_id": eff_grade,
        "total_results": total,
        "lectures": lecture_hits[:10],
        "videos": video_hits[:12],
        "files": file_hits[:10],
        "exams_and_ministerial": exam_hits,
        "curriculum_passages": rag_hits,
    }


@router.get("/ai/actions")
def list_ai_actions():
    return {"ok": True, "actions": [{"mode": k, "label": v} for k, v in ACTION_LABELS.items() if k != "ask"]}


@router.post("/ai/ask")
def ai_ask(req: AIAskIn, actor: dict = Depends(get_current_user)):
    res = ask_smart_assistant(
        user=actor,
        question=req.question.strip(),
        grade_id=req.grade_id,
        subject_id=req.subject_id,
        conversation_id=req.conversation_id,
        action_mode=req.action_mode or "ask",
        save_history=True,
    )
    if not res.get("ok"):
        raise HTTPException(status_code=res.get("status_code", 400), detail=res.get("error", "تعذر معالجة السؤال"))
    return res


@router.post("/ai/solve-image")
async def ai_solve_image(
    image: UploadFile = File(...),
    grade_id: int | None = Form(default=None),
    subject_id: int | None = Form(default=None),
    student_note: str = Form(""),
    actor: dict = Depends(get_current_user),
):
    ext = Path(image.filename or "q.png").suffix.lower()
    if ext not in (".png", ".jpg", ".jpeg", ".webp", ".bmp"):
        ext = ".png"
    fname = f"qocr_{actor['id']}_{secrets.token_hex(5)}{ext}"
    dest = IMAGES_DIR / fname
    dest.write_bytes(await image.read())
    res = solve_question_from_image(
        user=actor,
        image_path=dest,
        grade_id=grade_id,
        subject_id=subject_id,
        student_note=student_note,
    )
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error", "تعذر تحليل صورة السؤال"))
    res["uploaded_image_url"] = f"/api/media/image/{fname}"
    return res


@router.post("/ai/exam-assistant/generate")
def ai_generate_exam(req: SmartExamGenIn, actor: dict = Depends(get_current_user)):
    return generate_adaptive_practice_exam(
        user=actor,
        grade_id=req.grade_id,
        subject_id=req.subject_id,
        difficulty=req.difficulty,
        question_count=max(3, min(10, req.question_count)),
        from_past_mistakes=req.from_past_mistakes,
    )


@router.get("/ai/exam-assistant/analyze")
def ai_analyze_weaknesses(student_id: int | None = Query(default=None), actor: dict = Depends(get_current_user)):
    target = actor["id"]
    if student_id and actor["role"] in ("general_director", "admin_supervisor", "teacher"):
        target = student_id
    return {"ok": True, **analyze_student_weaknesses(target)}


# ---- Student AI Conversations History & Favorites ----
@router.get("/ai/conversations")
def list_conversations(
    subject_id: int | None = Query(default=None),
    q: str | None = Query(default=None),
    favorites_only: int = Query(default=0),
    actor: dict = Depends(get_current_user),
):
    where = ["c.user_id = ?"]
    params: list[Any] = [actor["id"]]
    if subject_id:
        where.append("c.subject_id = ?")
        params.append(subject_id)
    if q:
        where.append("(c.title LIKE ? OR EXISTS (SELECT 1 FROM ai_messages m WHERE m.conversation_id = c.id AND m.content LIKE ?))")
        params.extend([f"%{q}%", f"%{q}%"])
    if favorites_only:
        where.append("EXISTS (SELECT 1 FROM ai_messages m WHERE m.conversation_id = c.id AND m.is_favorite = 1)")

    with db_session() as conn:
        rows = dicts_from_rows(
            conn.execute(
                f"""
                SELECT c.*, s.name AS subject_name, g.name AS grade_name,
                       (SELECT COUNT(*) FROM ai_messages m WHERE m.conversation_id = c.id) AS messages_count,
                       (SELECT COUNT(*) FROM ai_messages m WHERE m.conversation_id = c.id AND m.is_favorite = 1) AS favorites_count
                FROM ai_conversations c
                LEFT JOIN subjects s ON s.id = c.subject_id
                LEFT JOIN grades g ON g.id = c.grade_id
                WHERE {' AND '.join(where)}
                ORDER BY c.updated_at DESC, c.id DESC
                """,
                params,
            ).fetchall()
        )
    return {"ok": True, "conversations": rows}


@router.get("/ai/conversations/{conv_id}")
def get_conversation_messages(conv_id: int, actor: dict = Depends(get_current_user)):
    with db_session() as conn:
        conv = conn.execute("SELECT * FROM ai_conversations WHERE id = ?", (conv_id,)).fetchone()
        if not conv:
            raise HTTPException(status_code=404, detail="المحادثة غير موجودة")
        if conv["user_id"] != actor["id"] and actor["role"] != "general_director":
            raise HTTPException(status_code=403, detail="غير مصرح لك بعرض هذه المحادثة")
        msgs = dicts_from_rows(conn.execute("SELECT * FROM ai_messages WHERE conversation_id = ? ORDER BY id ASC", (conv_id,)).fetchall())
        for m in msgs:
            try:
                m["citations"] = json.loads(m.pop("citations_json") or "[]")
            except Exception:
                m["citations"] = []
    return {"ok": True, "conversation": dict(conv), "messages": msgs}


@router.post("/ai/messages/{msg_id}/favorite")
def toggle_favorite(msg_id: int, actor: dict = Depends(get_current_user)):
    with db_session() as conn:
        m = conn.execute("SELECT user_id, is_favorite FROM ai_messages WHERE id = ?", (msg_id,)).fetchone()
        if not m or m["user_id"] != actor["id"]:
            raise HTTPException(status_code=404, detail="الرسالة غير موجودة")
        new_val = 0 if m["is_favorite"] else 1
        conn.execute("UPDATE ai_messages SET is_favorite = ? WHERE id = ?", (new_val, msg_id))
    return {"ok": True, "is_favorite": new_val}


@router.delete("/ai/conversations/{conv_id}")
def delete_conversation(conv_id: int, actor: dict = Depends(get_current_user)):
    with db_session() as conn:
        conv = conn.execute("SELECT user_id FROM ai_conversations WHERE id = ?", (conv_id,)).fetchone()
        if not conv:
            raise HTTPException(status_code=404, detail="المحادثة غير موجودة")
        if conv["user_id"] != actor["id"] and actor["role"] != "general_director":
            raise HTTPException(status_code=403, detail="لا يمكنك حذف هذه المحادثة")
        conn.execute("DELETE FROM ai_conversations WHERE id = ?", (conv_id,))
    return {"ok": True}


# ---- General Director AI Control Center (Section 11.11) ----
@router.get("/ai/admin/overview")
def ai_admin_overview(actor: dict = Depends(require_roles("general_director"))):
    settings = get_ai_settings_dict(include_decrypted_keys=True)
    # Never expose raw API keys — only masked previews & configured booleans!
    gem_raw = settings.pop("gemini_api_key", "")
    oai_raw = settings.pop("openai_api_key", "")
    settings["gemini_api_key_masked"] = mask_secret(gem_raw)
    settings["openai_api_key_masked"] = mask_secret(oai_raw)

    with db_session() as conn:
        stats = {
            "total_sources": conn.execute("SELECT COUNT(*) FROM ai_sources").fetchone()[0],
            "total_chunks": conn.execute("SELECT COUNT(*) FROM rag_chunks").fetchone()[0],
            "total_questions": conn.execute("SELECT COUNT(*) FROM ai_messages WHERE role = 'user'").fetchone()[0],
            "total_tokens": conn.execute("SELECT COALESCE(SUM(tokens_used), 0) FROM ai_messages").fetchone()[0],
            "total_cost_usd": round(conn.execute("SELECT COALESCE(SUM(cost_usd), 0) FROM ai_messages").fetchone()[0], 5),
        }
        sources = dicts_from_rows(
            conn.execute(
                """
                SELECT s.*, g.name AS grade_name, sub.name AS subject_name
                FROM ai_sources s
                LEFT JOIN grades g ON g.id = s.grade_id
                LEFT JOIN subjects sub ON sub.id = s.subject_id
                ORDER BY s.id DESC
                """
            ).fetchall()
        )
        recent_answers = dicts_from_rows(
            conn.execute(
                """
                SELECT m.id, m.user_id, u.full_name AS student_name, m.action_mode, m.content, m.is_grounded, m.tokens_used, m.cost_usd, m.created_at
                FROM ai_messages m JOIN users u ON u.id = m.user_id
                WHERE m.role = 'assistant'
                ORDER BY m.id DESC LIMIT 25
                """
            ).fetchall()
        )
        top_queries = dicts_from_rows(
            conn.execute(
                "SELECT query, COUNT(*) AS hits FROM search_logs GROUP BY query ORDER BY hits DESC LIMIT 10"
            ).fetchall()
        )
    return {
        "ok": True,
        "settings": settings,
        "stats": stats,
        "sources": sources,
        "recent_answers": recent_answers,
        "top_queries": top_queries,
    }


@router.put("/ai/admin/settings")
def ai_admin_update_settings(req: AISettingsUpdateIn, actor: dict = Depends(require_roles("general_director"))):
    with db_session() as conn:
        for key, val in [
            ("enabled", req.enabled),
            ("daily_limit_per_student", req.daily_limit_per_student),
            ("model_name", req.model_name),
            ("strict_grade_isolation", req.strict_grade_isolation),
        ]:
            if val is not None:
                conn.execute(
                    "INSERT INTO ai_settings (key, value, is_secret, updated_at) VALUES (?, ?, 0, datetime('now')) ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = datetime('now')",
                    (key, json.dumps(val)),
                )
        if req.gemini_api_key is not None and req.gemini_api_key.strip():
            conn.execute(
                "INSERT INTO ai_settings (key, value, is_secret, updated_at) VALUES ('gemini_api_key', ?, 1, datetime('now')) ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = datetime('now')",
                (encrypt_secret(req.gemini_api_key.strip()),),
            )
        if req.openai_api_key is not None and req.openai_api_key.strip():
            conn.execute(
                "INSERT INTO ai_settings (key, value, is_secret, updated_at) VALUES ('openai_api_key', ?, 1, datetime('now')) ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = datetime('now')",
                (encrypt_secret(req.openai_api_key.strip()),),
            )
    return {"ok": True, "message": "تم حفظ إعدادات الذكاء الاصطناعي وتشفير المفاتيح بأمان."}


@router.post("/ai/admin/toggle-entity")
def ai_toggle_entity(req: StageSubjectAIToggleIn, actor: dict = Depends(require_roles("general_director"))):
    with db_session() as conn:
        if req.entity_type == "stage":
            conn.execute("UPDATE stages SET ai_enabled = ? WHERE id = ?", (1 if req.ai_enabled else 0, req.entity_id))
        elif req.entity_type == "grade":
            conn.execute("UPDATE grades SET ai_enabled = ? WHERE id = ?", (1 if req.ai_enabled else 0, req.entity_id))
        elif req.entity_type == "subject":
            conn.execute("UPDATE subjects SET is_ai_enabled = ? WHERE id = ?", (1 if req.ai_enabled else 0, req.entity_id))
        else:
            raise HTTPException(status_code=400, detail="نوع العنصر غير صحيح")
    return {"ok": True}


@router.post("/ai/admin/sources/upload")
async def ai_upload_knowledge_source(
    title: str = Form(...),
    grade_id: int = Form(...),
    subject_id: int = Form(...),
    academic_year: str = Form(DEFAULT_ACADEMIC_YEAR),
    source_type: str = Form("pdf"),
    text_content: str = Form(""),
    pdf_file: UploadFile | None = File(default=None),
    actor: dict = Depends(require_roles("general_director", "admin_supervisor")),
):
    saved_pdf = None
    file_id = None
    with db_session() as conn:
        if pdf_file and pdf_file.filename:
            fname = f"rag_{secrets.token_hex(5)}.pdf"
            saved_pdf = PDFS_DIR / fname
            data = await pdf_file.read()
            saved_pdf.write_bytes(data)
            file_id = conn.execute(
                "INSERT INTO files (subject_id, grade_id, file_type, title, file_path, file_size_bytes) VALUES (?, ?, 'book', ?, ?, ?)",
                (subject_id, grade_id, title.strip(), f"pdfs/{fname}", len(data)),
            ).lastrowid
        src_id = conn.execute(
            "INSERT INTO ai_sources (title, source_type, grade_id, subject_id, academic_year, file_id, is_active) VALUES (?, ?, ?, ?, ?, ?, 1)",
            (title.strip(), source_type, grade_id, subject_id, academic_year, file_id),
        ).lastrowid

    chunks = 0
    if saved_pdf:
        pages, chunks = index_pdf_file(src_id, saved_pdf, grade_id, subject_id, academic_year)
        if file_id:
            with db_session() as conn:
                conn.execute("UPDATE files SET page_count = ? WHERE id = ?", (pages, file_id))
    elif text_content.strip():
        chunks = index_text_source(src_id, text_content.strip(), grade_id, subject_id, academic_year, heading=title.strip())
    return {"ok": True, "source_id": src_id, "chunks_indexed": chunks}


@router.delete("/ai/admin/sources/{source_id}")
def ai_delete_source(source_id: int, actor: dict = Depends(require_roles("general_director", "admin_supervisor"))):
    with db_session() as conn:
        clear_source_chunks(conn, source_id)
        conn.execute("DELETE FROM ai_sources WHERE id = ?", (source_id,))
    return {"ok": True, "message": "تم حذف المصدر وإزالته من فهرس RAG."}
