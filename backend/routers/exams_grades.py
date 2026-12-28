"""Exams, homework, Iraqi gradebook CRUD, and multi-format grade downloading (.xlsx, .csv, printable HTML/PDF)."""
from __future__ import annotations

import json
import secrets
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel

from backend.config import DEFAULT_ACADEMIC_YEAR, HOMEWORK_DIR
from backend.database import db_session, dict_from_row, dicts_from_rows
from backend.reports_export import (
    build_csv_report,
    build_excel_report,
    build_printable_html_report,
    build_simple_pdf_bytes,
)
from backend.security import can_access_student_data, get_current_user, require_roles

router = APIRouter(prefix="/api", tags=["Exams, Homework & Grades"])


class ExamQuestionIn(BaseModel):
    question_type: str  # mcq | true_false | written
    question_text: str
    options: list[str] = []
    correct_answer: str = ""
    model_rubric: str = ""
    marks: float = 10
    topic_tag: str = "عام"
    source_badge: str = "سؤال رسمي من المنهج"


class ExamCreateIn(BaseModel):
    subject_id: int
    grade_id: int
    title: str
    exam_type: str = "monthly"
    duration_minutes: int = 30
    total_marks: float = 100
    is_published: int = 1
    questions: list[ExamQuestionIn] = []


class ExamSubmitIn(BaseModel):
    answers: dict[str, str]


class ManualGradeIn(BaseModel):
    manual_score: float
    teacher_notes: str = ""


class HomeworkCreateIn(BaseModel):
    subject_id: int
    grade_id: int
    lecture_id: int | None = None
    title: str
    description: str = ""
    due_at: str | None = None
    max_score: float = 10


class HomeworkGradeIn(BaseModel):
    score: float
    teacher_feedback: str = ""


class GradeRecordUpsertIn(BaseModel):
    student_id: int
    subject_id: int
    grade_id: int | None = None
    academic_year: str = DEFAULT_ACADEMIC_YEAR
    month1: float | None = None
    month2: float | None = None
    midyear: float | None = None
    course2_month1: float | None = None
    course2_month2: float | None = None
    final_exam: float | None = None
    homework_avg: float | None = None
    online_exams_avg: float | None = None
    teacher_note: str = ""


def _calc_iraqi_averages(req: GradeRecordUpsertIn) -> dict[str, Any]:
    def avg(vals):
        present = [float(v) for v in vals if v is not None]
        return round(sum(present) / len(present), 1) if present else None

    c1 = avg([req.month1, req.month2])
    c2 = avg([req.course2_month1, req.course2_month2])
    sae = avg([c1, req.midyear, c2])
    final_sc = avg([sae, req.final_exam]) if (sae is not None and req.final_exam is not None) else sae

    if final_sc is None:
        status_txt = "قيد الرصد"
    elif final_sc >= 90:
        status_txt = "ناجح — متفوق"
    elif final_sc >= 80:
        status_txt = "ناجح — جيد جداً"
    elif final_sc >= 60:
        status_txt = "ناجح — جيد"
    elif final_sc >= 50:
        status_txt = "ناجح — مقبول"
    else:
        status_txt = "راسب / يحتاج متابعة"
    return {
        "course1_avg": c1,
        "course2_avg": c2,
        "annual_endeavor": sae,
        "final_score": final_sc,
        "grade_status": status_txt,
    }


# ---- Exams ----
@router.get("/exams")
def list_exams(grade_id: int | None = Query(default=None), subject_id: int | None = Query(default=None), actor: dict = Depends(get_current_user)):
    where = ["1=1"]
    params: list[Any] = []
    if grade_id:
        where.append("e.grade_id = ?")
        params.append(grade_id)
    if subject_id:
        where.append("e.subject_id = ?")
        params.append(subject_id)
    if actor["role"] == "student":
        where.append("(e.is_published = 1 AND (e.is_ai_generated = 0 OR e.created_by_student_id = ?))")
        params.append(actor["id"])
    with db_session() as conn:
        rows = dicts_from_rows(
            conn.execute(
                f"""
                SELECT e.*, s.name AS subject_name, g.name AS grade_name, u.full_name AS teacher_name,
                       (SELECT COUNT(*) FROM exam_questions q WHERE q.exam_id = e.id) AS questions_count,
                       (SELECT COUNT(*) FROM exam_attempts a WHERE a.exam_id = e.id) AS attempts_count
                FROM exams e
                LEFT JOIN subjects s ON s.id = e.subject_id
                LEFT JOIN grades g ON g.id = e.grade_id
                LEFT JOIN users u ON u.id = e.teacher_id
                WHERE {' AND '.join(where)}
                ORDER BY e.id DESC
                """,
                params,
            ).fetchall()
        )
        if actor["role"] == "student":
            for r in rows:
                att = dict_from_row(conn.execute("SELECT id, total_score, max_score, percentage, grading_status, submitted_at FROM exam_attempts WHERE exam_id = ? AND student_id = ? ORDER BY id DESC LIMIT 1", (r["id"], actor["id"])).fetchone())
                r["my_attempt"] = att
    return {"ok": True, "exams": rows}


@router.get("/exams/{exam_id}")
def get_exam_detail(exam_id: int, actor: dict = Depends(get_current_user)):
    with db_session() as conn:
        ex = dict_from_row(
            conn.execute(
                """
                SELECT e.*, s.name AS subject_name, g.name AS grade_name
                FROM exams e
                LEFT JOIN subjects s ON s.id = e.subject_id
                LEFT JOIN grades g ON g.id = e.grade_id
                WHERE e.id = ?
                """,
                (exam_id,),
            ).fetchone()
        )
        if not ex:
            raise HTTPException(status_code=404, detail="الاختبار غير موجود")
        qs = dicts_from_rows(conn.execute("SELECT * FROM exam_questions WHERE exam_id = ? ORDER BY sort_order, id", (exam_id,)).fetchall())
        for q in qs:
            try:
                q["options"] = json.loads(q.pop("options_json") or "[]")
            except Exception:
                q["options"] = []
            if actor["role"] == "student":
                q.pop("correct_answer", None)
                q.pop("model_rubric", None)
        ex["questions"] = qs
    return {"ok": True, "exam": ex}


@router.post("/exams")
def create_exam(req: ExamCreateIn, actor: dict = Depends(require_roles("general_director", "admin_supervisor", "teacher"))):
    with db_session() as conn:
        total = req.total_marks or sum(q.marks for q in req.questions) or 100
        cur = conn.execute(
            """
            INSERT INTO exams (subject_id, grade_id, teacher_id, title, exam_type, duration_minutes, total_marks, is_published, is_ai_generated)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (req.subject_id, req.grade_id, actor["id"], req.title.strip(), req.exam_type, req.duration_minutes, total, req.is_published),
        )
        eid = cur.lastrowid
        for idx, q in enumerate(req.questions, start=1):
            conn.execute(
                """
                INSERT INTO exam_questions (exam_id, question_type, question_text, options_json, correct_answer, model_rubric, marks, topic_tag, source_badge, sort_order)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (eid, q.question_type, q.question_text.strip(), json.dumps(q.options, ensure_ascii=False), q.correct_answer, q.model_rubric, q.marks, q.topic_tag, q.source_badge, idx),
            )
        conn.execute(
            "INSERT INTO notifications (role_target, grade_target, event_type, title, body, link_view) VALUES ('student', ?, 'exam', 'اختبار جديد', ?, 'exams')",
            (req.grade_id, f"تم إضافة اختبار جديد: {req.title.strip()}"),
        )
    return {"ok": True, "exam_id": eid}


@router.post("/exams/{exam_id}/submit")
def submit_exam(exam_id: int, req: ExamSubmitIn, actor: dict = Depends(get_current_user)):
    with db_session() as conn:
        ex = conn.execute("SELECT * FROM exams WHERE id = ?", (exam_id,)).fetchone()
        if not ex:
            raise HTTPException(status_code=404, detail="الاختبار غير موجود")
        qs = conn.execute("SELECT * FROM exam_questions WHERE exam_id = ? ORDER BY sort_order, id", (exam_id,)).fetchall()
        auto_score = 0.0
        max_score = 0.0
        has_written = False
        feedback_items = []
        for q in qs:
            max_score += float(q["marks"])
            user_ans = str(req.answers.get(str(q["id"]), "")).strip()
            if q["question_type"] in ("mcq", "true_false"):
                is_ok = user_ans == str(q["correct_answer"]).strip()
                if is_ok:
                    auto_score += float(q["marks"])
                feedback_items.append({
                    "question_id": q["id"],
                    "correct": is_ok,
                    "correct_answer": q["correct_answer"],
                    "your_answer": user_ans,
                    "topic_tag": q["topic_tag"],
                })
            else:
                has_written = True
                feedback_items.append({
                    "question_id": q["id"],
                    "correct": None,
                    "your_answer": user_ans,
                    "model_rubric": q["model_rubric"],
                    "topic_tag": q["topic_tag"],
                })

        status_str = "pending_manual" if has_written else "graded"
        total_score = auto_score
        pct = round((total_score / max_score) * 100, 1) if max_score else 0
        cur = conn.execute(
            """
            INSERT INTO exam_attempts (exam_id, student_id, submitted_at, auto_score, manual_score, total_score, max_score, percentage, grading_status, answers_json, analysis_json)
            VALUES (?, ?, datetime('now'), ?, 0, ?, ?, ?, ?, ?, ?)
            """,
            (exam_id, actor["id"], auto_score, total_score, max_score, pct, status_str, json.dumps(req.answers, ensure_ascii=False), json.dumps(feedback_items, ensure_ascii=False)),
        )
        att_id = cur.lastrowid
        # Award points for student
        if actor["role"] == "student":
            conn.execute("UPDATE student_profiles SET points = points + ? WHERE user_id = ?", (int(auto_score // 2), actor["id"]))
        conn.execute(
            "INSERT INTO notifications (user_id, event_type, title, body, link_view) VALUES (?, 'exam', 'تم استلام إجابتك', ?, 'exams')",
            (actor["id"], f"درجتك التلقائية في «{ex['title']}»: {auto_score}/{max_score}" + (" (بانتظار تصحيح الأسئلة التحريرية)" if has_written else "")),
        )
    return {
        "ok": True,
        "attempt_id": att_id,
        "auto_score": auto_score,
        "max_score": max_score,
        "percentage": pct,
        "grading_status": status_str,
        "feedback": feedback_items,
    }


@router.get("/exams/{exam_id}/attempts")
def list_exam_attempts(exam_id: int, actor: dict = Depends(require_roles("general_director", "admin_supervisor", "teacher"))):
    with db_session() as conn:
        rows = dicts_from_rows(
            conn.execute(
                """
                SELECT a.*, u.full_name AS student_name, sp.student_code, g.name AS grade_name
                FROM exam_attempts a
                JOIN users u ON u.id = a.student_id
                LEFT JOIN student_profiles sp ON sp.user_id = a.student_id
                LEFT JOIN grades g ON g.id = sp.grade_id
                WHERE a.exam_id = ?
                ORDER BY a.id DESC
                """,
                (exam_id,),
            ).fetchall()
        )
    return {"ok": True, "attempts": rows}


@router.post("/attempts/{attempt_id}/grade")
def manual_grade_attempt(attempt_id: int, req: ManualGradeIn, actor: dict = Depends(require_roles("general_director", "admin_supervisor", "teacher"))):
    with db_session() as conn:
        att = conn.execute("SELECT a.*, e.title FROM exam_attempts a JOIN exams e ON e.id = a.exam_id WHERE a.id = ?", (attempt_id,)).fetchone()
        if not att:
            raise HTTPException(status_code=404, detail="المحاولة غير موجودة")
        total = min(float(att["max_score"]), float(att["auto_score"]) + float(req.manual_score))
        pct = round((total / float(att["max_score"])) * 100, 1) if att["max_score"] else 0
        conn.execute(
            """
            UPDATE exam_attempts SET manual_score = ?, total_score = ?, percentage = ?, grading_status = 'graded', teacher_notes = ?
            WHERE id = ?
            """,
            (req.manual_score, total, pct, req.teacher_notes, attempt_id),
        )
        conn.execute(
            "INSERT INTO notifications (user_id, event_type, title, body, link_view) VALUES (?, 'grade', 'تم تصحيح اختبارك', ?, 'grades')",
            (att["student_id"], f"حصلت على {total}/{att['max_score']} ({pct}%) في «{att['title']}»"),
        )
    return {"ok": True, "total_score": total, "percentage": pct}


# ---- Homework ----
@router.get("/homework")
def list_homework(grade_id: int | None = Query(default=None), subject_id: int | None = Query(default=None), actor: dict = Depends(get_current_user)):
    where = ["1=1"]
    params: list[Any] = []
    if grade_id:
        where.append("h.grade_id = ?")
        params.append(grade_id)
    if subject_id:
        where.append("h.subject_id = ?")
        params.append(subject_id)
    with db_session() as conn:
        rows = dicts_from_rows(
            conn.execute(
                f"""
                SELECT h.*, s.name AS subject_name, g.name AS grade_name, u.full_name AS teacher_name,
                       (SELECT COUNT(*) FROM homework_submissions hs WHERE hs.homework_id = h.id) AS submissions_count
                FROM homework h
                LEFT JOIN subjects s ON s.id = h.subject_id
                LEFT JOIN grades g ON g.id = h.grade_id
                LEFT JOIN users u ON u.id = h.teacher_id
                WHERE {' AND '.join(where)}
                ORDER BY h.id DESC
                """,
                params,
            ).fetchall()
        )
        if actor["role"] == "student":
            for r in rows:
                sub = dict_from_row(conn.execute("SELECT * FROM homework_submissions WHERE homework_id = ? AND student_id = ?", (r["id"], actor["id"])).fetchone())
                r["my_submission"] = sub
    return {"ok": True, "homework": rows}


@router.post("/homework")
def create_homework(req: HomeworkCreateIn, actor: dict = Depends(require_roles("general_director", "admin_supervisor", "teacher"))):
    with db_session() as conn:
        cur = conn.execute(
            "INSERT INTO homework (subject_id, grade_id, lecture_id, teacher_id, title, description, due_at, max_score) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (req.subject_id, req.grade_id, req.lecture_id, actor["id"], req.title.strip(), req.description.strip(), req.due_at, req.max_score),
        )
        conn.execute(
            "INSERT INTO notifications (role_target, grade_target, event_type, title, body, link_view) VALUES ('student', ?, 'homework', 'واجب منزلي جديد', ?, 'homework')",
            (req.grade_id, req.title.strip()),
        )
    return {"ok": True, "id": cur.lastrowid}


@router.post("/homework/{hw_id}/submit")
async def submit_homework(
    hw_id: int,
    answer_text: str = Form(""),
    solution_file: UploadFile | None = File(default=None),
    actor: dict = Depends(get_current_user),
):
    saved_rel = ""
    if solution_file and solution_file.filename:
        ext = Path(solution_file.filename).suffix.lower() or ".bin"
        fname = f"hw_{hw_id}_{actor['id']}_{secrets.token_hex(4)}{ext}"
        dest = HOMEWORK_DIR / fname
        dest.write_bytes(await solution_file.read())
        saved_rel = f"homework/{fname}"

    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO homework_submissions (homework_id, student_id, answer_text, file_path, status, submitted_at)
            VALUES (?, ?, ?, ?, 'submitted', datetime('now'))
            ON CONFLICT(homework_id, student_id) DO UPDATE SET
                answer_text = excluded.answer_text,
                file_path = CASE WHEN excluded.file_path != '' THEN excluded.file_path ELSE homework_submissions.file_path END,
                status = 'submitted',
                submitted_at = datetime('now')
            """,
            (hw_id, actor["id"], answer_text.strip(), saved_rel),
        )
    return {"ok": True, "message": "تم رفع حل الواجب بنجاح."}


@router.get("/homework/{hw_id}/submissions")
def list_hw_submissions(hw_id: int, actor: dict = Depends(require_roles("general_director", "admin_supervisor", "teacher"))):
    with db_session() as conn:
        rows = dicts_from_rows(
            conn.execute(
                """
                SELECT hs.*, u.full_name AS student_name, sp.student_code
                FROM homework_submissions hs
                JOIN users u ON u.id = hs.student_id
                LEFT JOIN student_profiles sp ON sp.user_id = hs.student_id
                WHERE hs.homework_id = ? ORDER BY hs.id DESC
                """,
                (hw_id,),
            ).fetchall()
        )
    return {"ok": True, "submissions": rows}


@router.post("/homework/submissions/{sub_id}/grade")
def grade_hw_submission(sub_id: int, req: HomeworkGradeIn, actor: dict = Depends(require_roles("general_director", "admin_supervisor", "teacher"))):
    with db_session() as conn:
        sub = conn.execute("SELECT student_id, homework_id FROM homework_submissions WHERE id = ?", (sub_id,)).fetchone()
        if not sub:
            raise HTTPException(status_code=404, detail="الحل غير موجود")
        conn.execute(
            "UPDATE homework_submissions SET score = ?, teacher_feedback = ?, status = 'graded', graded_at = datetime('now') WHERE id = ?",
            (req.score, req.teacher_feedback, sub_id),
        )
        conn.execute(
            "INSERT INTO notifications (user_id, event_type, title, body, link_view) VALUES (?, 'grade', 'تم تصحيح الواجب', ?, 'homework')",
            (sub["student_id"], f"درجتك: {req.score} — {req.teacher_feedback[:90]}"),
        )
    return {"ok": True}


# ---- Iraqi Gradebook CRUD & Multi-Format Grade Download (.xlsx / .csv / PDF) ----
def _fetch_scoped_grade_rows(
    actor: dict,
    grade_id: int | None = None,
    subject_id: int | None = None,
    student_id: int | None = None,
    academic_year: str | None = None,
) -> list[dict[str, Any]]:
    where = ["1=1"]
    params: list[Any] = []

    if actor["role"] == "student":
        where.append("gr.student_id = ?")
        params.append(actor["id"])
    elif actor["role"] == "parent":
        if student_id:
            if not can_access_student_data(actor, student_id):
                raise HTTPException(status_code=403, detail="هذا الطالب غير مرتبط بحساب ولي الأمر")
            where.append("gr.student_id = ?")
            params.append(student_id)
        else:
            where.append("gr.student_id IN (SELECT student_id FROM parent_student_links WHERE parent_id = ?)")
            params.append(actor["id"])
    else:
        if student_id:
            where.append("gr.student_id = ?")
            params.append(student_id)

    if grade_id:
        where.append("gr.grade_id = ?")
        params.append(grade_id)
    if subject_id:
        where.append("gr.subject_id = ?")
        params.append(subject_id)
    if academic_year:
        where.append("gr.academic_year = ?")
        params.append(academic_year)

    with db_session() as conn:
        rows = dicts_from_rows(
            conn.execute(
                f"""
                SELECT gr.*, u.full_name AS student_name, sp.student_code, sec.name AS section_name,
                       g.name AS grade_name, s.name AS subject_name
                FROM grade_records gr
                JOIN users u ON u.id = gr.student_id
                LEFT JOIN student_profiles sp ON sp.user_id = gr.student_id
                LEFT JOIN sections sec ON sec.id = sp.section_id
                LEFT JOIN grades g ON g.id = gr.grade_id
                LEFT JOIN subjects s ON s.id = gr.subject_id
                WHERE {' AND '.join(where)}
                ORDER BY gr.grade_id, s.name, u.full_name
                """,
                params,
            ).fetchall()
        )
    return rows


@router.get("/grades")
def list_grades(
    grade_id: int | None = Query(default=None),
    subject_id: int | None = Query(default=None),
    student_id: int | None = Query(default=None),
    academic_year: str | None = Query(default=None),
    actor: dict = Depends(get_current_user),
):
    rows = _fetch_scoped_grade_rows(actor, grade_id, subject_id, student_id, academic_year)
    return {"ok": True, "grades": rows}


@router.post("/grades")
@router.put("/grades")
def upsert_grade(req: GradeRecordUpsertIn, actor: dict = Depends(require_roles("general_director", "admin_supervisor", "teacher"))):
    calc = _calc_iraqi_averages(req)
    with db_session() as conn:
        gid = req.grade_id
        if not gid:
            sp = conn.execute("SELECT grade_id FROM student_profiles WHERE user_id = ?", (req.student_id,)).fetchone()
            gid = sp["grade_id"] if sp else 1
        conn.execute(
            """
            INSERT INTO grade_records
            (student_id, subject_id, grade_id, academic_year, month1, month2, course1_avg, midyear, course2_month1, course2_month2, course2_avg, annual_endeavor, final_exam, final_score, homework_avg, online_exams_avg, grade_status, teacher_note, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
            ON CONFLICT(student_id, subject_id, academic_year) DO UPDATE SET
                month1 = excluded.month1, month2 = excluded.month2, course1_avg = excluded.course1_avg,
                midyear = excluded.midyear, course2_month1 = excluded.course2_month1, course2_month2 = excluded.course2_month2,
                course2_avg = excluded.course2_avg, annual_endeavor = excluded.annual_endeavor,
                final_exam = excluded.final_exam, final_score = excluded.final_score,
                homework_avg = excluded.homework_avg, online_exams_avg = excluded.online_exams_avg,
                grade_status = excluded.grade_status, teacher_note = excluded.teacher_note, updated_at = datetime('now')
            """,
            (
                req.student_id, req.subject_id, gid, req.academic_year,
                req.month1, req.month2, calc["course1_avg"], req.midyear,
                req.course2_month1, req.course2_month2, calc["course2_avg"],
                calc["annual_endeavor"], req.final_exam, calc["final_score"],
                req.homework_avg, req.online_exams_avg, calc["grade_status"], req.teacher_note,
            ),
        )
        conn.execute(
            "INSERT INTO notifications (user_id, event_type, title, body, link_view) VALUES (?, 'grade', 'تحديث الدرجات', ?, 'grades')",
            (req.student_id, f"تم تحديث درجاتك — السعي السنوي: {calc['annual_endeavor'] or '—'} | النتيجة النهائية: {calc['final_score'] or '—'}"),
        )
    return {"ok": True, "computed": calc}


@router.get("/grades/export")
def export_grades(
    format: str = Query(default="xlsx", pattern="^(xlsx|csv|pdf|html)$"),
    grade_id: int | None = Query(default=None),
    subject_id: int | None = Query(default=None),
    student_id: int | None = Query(default=None),
    academic_year: str | None = Query(default=None),
    actor: dict = Depends(get_current_user),
):
    """Download Iraqi official grades sheet in Excel (.xlsx), UTF-8 CSV, or printable official PDF/HTML."""
    rows_raw = _fetch_scoped_grade_rows(actor, grade_id, subject_id, student_id, academic_year)
    headers = [
        "رمز الطالب", "اسم الطالب", "الصف", "الشعبة", "المادة", "السنة",
        "شهر 1 ف1", "شهر 2 ف1", "معدل ف1", "نصف السنة",
        "شهر 1 ف2", "شهر 2 ف2", "معدل ف2", "السعي السنوي",
        "الامتحان النهائي", "الدرجة النهائية", "الواجبات (10)", "الاختبارات الإلكترونية", "الحالة", "ملاحظات",
    ]
    data_rows = [
        [
            r.get("student_code", ""), r.get("student_name", ""), r.get("grade_name", ""), r.get("section_name", ""),
            r.get("subject_name", ""), r.get("academic_year", ""),
            r.get("month1"), r.get("month2"), r.get("course1_avg"), r.get("midyear"),
            r.get("course2_month1"), r.get("course2_month2"), r.get("course2_avg"), r.get("annual_endeavor"),
            r.get("final_exam"), r.get("final_score"), r.get("homework_avg"), r.get("online_exams_avg"),
            r.get("grade_status", ""), r.get("teacher_note", ""),
        ]
        for r in rows_raw
    ]
    finals = [float(r["final_score"]) for r in rows_raw if r.get("final_score") is not None]
    avg_all = round(sum(finals) / len(finals), 1) if finals else 0
    passed_cnt = sum(1 for v in finals if v >= 50)
    summary = [
        ("عدد السجلات المصدرة", len(rows_raw)),
        ("المعدل العام", f"{avg_all}%"),
        ("عدد الناجحين", f"{passed_cnt} من {len(finals)}"),
    ]
    title = "كشف الدرجات الرسمي"
    subtitle = f"المصدر: {actor['full_name']} | السنة الدراسية: {academic_year or DEFAULT_ACADEMIC_YEAR}"

    if format == "xlsx":
        blob = build_excel_report(title, subtitle, headers, data_rows, summary)
        return Response(
            content=blob,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": 'attachment; filename="amer_grades_sheet.xlsx"'},
        )
    if format == "csv":
        blob = build_csv_report(headers, data_rows)
        return Response(
            content=blob,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="amer_grades_sheet.csv"'},
        )
    if format == "pdf":
        # Check whether browser asks for printable HTML view or binary PDF download
        html_doc = build_printable_html_report(title, subtitle, headers, data_rows, summary)
        return HTMLResponse(
            content=html_doc,
            headers={"X-Export-Format": "printable-pdf-html"},
        )
    html_doc = build_printable_html_report(title, subtitle, headers, data_rows, summary)
    return HTMLResponse(content=html_doc)


@router.get("/exams/{exam_id}/export")
def export_exam_results(
    exam_id: int,
    format: str = Query(default="xlsx", pattern="^(xlsx|csv|pdf|html)$"),
    actor: dict = Depends(require_roles("general_director", "admin_supervisor", "teacher")),
):
    with db_session() as conn:
        ex = dict_from_row(conn.execute("SELECT e.*, s.name AS subject_name, g.name AS grade_name FROM exams e LEFT JOIN subjects s ON s.id = e.subject_id LEFT JOIN grades g ON g.id = e.grade_id WHERE e.id = ?", (exam_id,)).fetchone())
        if not ex:
            raise HTTPException(status_code=404, detail="الاختبار غير موجود")
        atts = dicts_from_rows(
            conn.execute(
                """
                SELECT a.*, u.full_name AS student_name, sp.student_code
                FROM exam_attempts a
                JOIN users u ON u.id = a.student_id
                LEFT JOIN student_profiles sp ON sp.user_id = a.student_id
                WHERE a.exam_id = ?
                ORDER BY a.total_score DESC
                """,
                (exam_id,),
            ).fetchall()
        )
    headers = ["رمز الطالب", "اسم الطالب", "التصحيح التلقائي", "التصحيح اليدوي", "المجموع", "من", "النسبة %", "حالة التصحيح", "تاريخ التسليم", "ملاحظات المدرس"]
    data_rows = [
        [a.get("student_code", ""), a["student_name"], a["auto_score"], a["manual_score"], a["total_score"], a["max_score"], a["percentage"], a["grading_status"], a["submitted_at"], a["teacher_notes"]]
        for a in atts
    ]
    title = f"نتائج اختبار: {ex['title']}"
    subtitle = f"الصف: {ex.get('grade_name','')} | المادة: {ex.get('subject_name','')}"
    if format == "xlsx":
        return Response(
            content=build_excel_report(title, subtitle, headers, data_rows),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="exam_{exam_id}_results.xlsx"'},
        )
    if format == "csv":
        return Response(
            content=build_csv_report(headers, data_rows),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="exam_{exam_id}_results.csv"'},
        )
    return HTMLResponse(content=build_printable_html_report(title, subtitle, headers, data_rows))
