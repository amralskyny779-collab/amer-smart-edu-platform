"""Enterprise features: Parents, Weekly Schedules, Live Broadcasts, Leaderboard & Certificates, Subscriptions & Payments, Notifications, 11 Exportable Reports, Offline Sync, Online Backup & Restore."""
from __future__ import annotations

import json
import secrets
import shutil
import sqlite3
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, Response
from pydantic import BaseModel

from backend.ai_assistant import ask_smart_assistant
from backend.config import BACKUPS_DIR, DB_PATH, DEFAULT_ACADEMIC_YEAR, PLATFORM_NAME, RECORDINGS_DIR
from backend.database import db_session, dict_from_row, dicts_from_rows
from backend.reports_export import build_excel_report, build_printable_html_report
from backend.security import can_access_student_data, generate_verify_code, get_current_user, require_roles

router = APIRouter(prefix="/api", tags=["Enterprise & Admin"])


class ParentLinkIn(BaseModel):
    parent_id: int
    student_id: int
    relation: str = "الأب"


class ScheduleIn(BaseModel):
    grade_id: int
    section_id: int | None = None
    subject_id: int
    teacher_id: int | None = None
    day_of_week: str
    start_time: str
    end_time: str
    room_or_link: str = "قاعة رقم 1"
    notes: str = ""


class LiveSessionIn(BaseModel):
    subject_id: int
    grade_id: int
    title: str
    scheduled_at: str
    status: str = "scheduled"
    stream_url: str = ""


class LiveQuestionIn(BaseModel):
    question_text: str


class LiveAnswerIn(BaseModel):
    answer_text: str


class CertificateIn(BaseModel):
    student_id: int
    grade_id: int | None = None
    subject_id: int | None = None
    course_title: str
    achievement_text: str = "لإتمامه المقرر بتفوق وتميز"
    score_percent: float = 95.0


class SubscriptionIn(BaseModel):
    student_id: int
    plan_type: str = "monthly"
    grade_id: int | None = None
    subject_id: int | None = None
    amount_iqd: int = 25000
    duration_days: int = 30
    gateway: str = "zaincash"
    transaction_ref: str = ""


class BroadcastNotifIn(BaseModel):
    role_target: str = ""
    grade_target: int | None = None
    title: str
    body: str
    event_type: str = "announcement"


class SyncBatchIn(BaseModel):
    watch_progress: list[dict[str, Any]] = []
    queued_ai_questions: list[dict[str, Any]] = []


# ---- Dashboard Summary (All Roles) ----
@router.get("/dashboard/summary")
def dashboard_summary(actor: dict = Depends(get_current_user)):
    with db_session() as conn:
        if actor["role"] == "student":
            gid = actor.get("grade_id")
            lec_total = conn.execute("SELECT COUNT(*) FROM lectures WHERE grade_id = ? AND status = 'published'", (gid,)).fetchone()[0] if gid else 0
            lec_done = conn.execute("SELECT COUNT(*) FROM watch_logs WHERE student_id = ? AND completed = 1", (actor["id"],)).fetchone()[0]
            subj_cnt = conn.execute("SELECT COUNT(*) FROM subjects WHERE grade_id = ?", (gid,)).fetchone()[0] if gid else 0
            hw_cnt = conn.execute("SELECT COUNT(*) FROM homework WHERE grade_id = ?", (gid,)).fetchone()[0] if gid else 0
            exam_cnt = conn.execute("SELECT COUNT(*) FROM exams WHERE grade_id = ? AND is_published = 1 AND is_ai_generated = 0", (gid,)).fetchone()[0] if gid else 0
            avg_grade = conn.execute("SELECT ROUND(AVG(final_score), 1) FROM grade_records WHERE student_id = ?", (actor["id"],)).fetchone()[0] or 0
            unread = conn.execute("SELECT COUNT(*) FROM notifications WHERE (user_id = ? OR (role_target = 'student' AND (grade_target IS NULL OR grade_target = ?))) AND is_read = 0", (actor["id"], gid)).fetchone()[0]
            pct = round((lec_done / lec_total) * 100) if lec_total else 0
            return {
                "ok": True,
                "role": "student",
                "metrics": {
                    "subjects_count": subj_cnt,
                    "lectures_total": lec_total,
                    "lectures_completed": lec_done,
                    "completion_percent": pct,
                    "homework_count": hw_cnt,
                    "exams_count": exam_cnt,
                    "average_grade": avg_grade,
                    "points": actor.get("points") or 0,
                    "unread_notifications": unread,
                },
            }
        if actor["role"] == "parent":
            children = conn.execute("SELECT COUNT(*) FROM parent_student_links WHERE parent_id = ?", (actor["id"],)).fetchone()[0]
            unread = conn.execute("SELECT COUNT(*) FROM notifications WHERE (user_id = ? OR role_target = 'parent') AND is_read = 0", (actor["id"],)).fetchone()[0]
            return {"ok": True, "role": "parent", "metrics": {"linked_children": children, "unread_notifications": unread}}

        return {
            "ok": True,
            "role": actor["role"],
            "metrics": {
                "students_count": conn.execute("SELECT COUNT(*) FROM users WHERE role = 'student'").fetchone()[0],
                "teachers_count": conn.execute("SELECT COUNT(*) FROM users WHERE role = 'teacher'").fetchone()[0],
                "parents_count": conn.execute("SELECT COUNT(*) FROM users WHERE role = 'parent'").fetchone()[0],
                "stages_count": conn.execute("SELECT COUNT(*) FROM stages").fetchone()[0],
                "grades_count": conn.execute("SELECT COUNT(*) FROM grades").fetchone()[0],
                "subjects_count": conn.execute("SELECT COUNT(*) FROM subjects").fetchone()[0],
                "lectures_count": conn.execute("SELECT COUNT(*) FROM lectures").fetchone()[0],
                "videos_count": conn.execute("SELECT COUNT(*) FROM videos").fetchone()[0],
                "exams_count": conn.execute("SELECT COUNT(*) FROM exams").fetchone()[0],
                "total_views": conn.execute("SELECT COALESCE(SUM(views_count), 0) FROM lectures").fetchone()[0],
                "total_downloads": conn.execute("SELECT COALESCE(SUM(downloads_count), 0) FROM lectures").fetchone()[0],
                "active_subscriptions": conn.execute("SELECT COUNT(*) FROM subscriptions WHERE status = 'active'").fetchone()[0],
                "revenue_iqd": conn.execute("SELECT COALESCE(SUM(amount_iqd), 0) FROM payments WHERE status = 'completed'").fetchone()[0],
                "ai_questions_count": conn.execute("SELECT COUNT(*) FROM ai_messages WHERE role = 'user'").fetchone()[0],
                "rag_chunks_count": conn.execute("SELECT COUNT(*) FROM rag_chunks").fetchone()[0],
            },
        }


# ---- Parent System (Section 12) ----
@router.post("/parent/link")
def link_parent_child(req: ParentLinkIn, actor: dict = Depends(require_roles("general_director", "admin_supervisor"))):
    with db_session() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO parent_student_links (parent_id, student_id, relation) VALUES (?, ?, ?)",
            (req.parent_id, req.student_id, req.relation),
        )
    return {"ok": True}


@router.get("/parent/children")
def parent_children(actor: dict = Depends(get_current_user)):
    with db_session() as conn:
        if actor["role"] == "parent":
            rows = dicts_from_rows(
                conn.execute(
                    """
                    SELECT u.id, u.full_name, u.username, sp.student_code, sp.grade_id, sp.points,
                           g.name AS grade_name, sec.name AS section_name, psl.relation
                    FROM parent_student_links psl
                    JOIN users u ON u.id = psl.student_id
                    LEFT JOIN student_profiles sp ON sp.user_id = u.id
                    LEFT JOIN grades g ON g.id = sp.grade_id
                    LEFT JOIN sections sec ON sec.id = sp.section_id
                    WHERE psl.parent_id = ?
                    """,
                    (actor["id"],),
                ).fetchall()
            )
        elif actor["role"] in ("general_director", "admin_supervisor"):
            rows = dicts_from_rows(
                conn.execute(
                    """
                    SELECT psl.id AS link_id, psl.relation, pu.full_name AS parent_name, su.id, su.full_name, sp.student_code, g.name AS grade_name
                    FROM parent_student_links psl
                    JOIN users pu ON pu.id = psl.parent_id
                    JOIN users su ON su.id = psl.student_id
                    LEFT JOIN student_profiles sp ON sp.user_id = su.id
                    LEFT JOIN grades g ON g.id = sp.grade_id
                    """
                ).fetchall()
            )
        else:
            raise HTTPException(status_code=403, detail="غير مصرح")
    return {"ok": True, "children": rows}


@router.get("/parent/child/{student_id}/overview")
def parent_child_overview(student_id: int, actor: dict = Depends(get_current_user)):
    if not can_access_student_data(actor, student_id):
        raise HTTPException(status_code=403, detail="لا يمكنك الاطلاع على بيانات هذا الطالب")
    with db_session() as conn:
        student = dict_from_row(
            conn.execute(
                """
                SELECT u.id, u.full_name, sp.student_code, sp.grade_id, sp.points, g.name AS grade_name, sec.name AS section_name
                FROM users u LEFT JOIN student_profiles sp ON sp.user_id = u.id
                LEFT JOIN grades g ON g.id = sp.grade_id LEFT JOIN sections sec ON sec.id = sp.section_id
                WHERE u.id = ?
                """,
                (student_id,),
            ).fetchone()
        )
        grades = dicts_from_rows(
            conn.execute(
                "SELECT gr.*, s.name AS subject_name FROM grade_records gr JOIN subjects s ON s.id = gr.subject_id WHERE gr.student_id = ?",
                (student_id,),
            ).fetchall()
        )
        attempts = dicts_from_rows(
            conn.execute(
                "SELECT a.*, e.title AS exam_title FROM exam_attempts a JOIN exams e ON e.id = a.exam_id WHERE a.student_id = ? ORDER BY a.id DESC LIMIT 10",
                (student_id,),
            ).fetchall()
        )
        homework_subs = dicts_from_rows(
            conn.execute(
                """
                SELECT hs.*, h.title AS hw_title, h.max_score, s.name AS subject_name
                FROM homework_submissions hs
                JOIN homework h ON h.id = hs.homework_id
                JOIN subjects s ON s.id = h.subject_id
                WHERE hs.student_id = ? ORDER BY hs.id DESC
                """,
                (student_id,),
            ).fetchall()
        )
        total_lecs = conn.execute("SELECT COUNT(*) FROM lectures WHERE grade_id = ? AND status = 'published'", (student["grade_id"],)).fetchone()[0] if student and student.get("grade_id") else 0
        done_lecs = conn.execute("SELECT COUNT(*) FROM watch_logs WHERE student_id = ? AND completed = 1", (student_id,)).fetchone()[0]
    return {
        "ok": True,
        "student": student,
        "grades": grades,
        "exam_attempts": attempts,
        "homework_submissions": homework_subs,
        "completion": {"completed_lectures": done_lecs, "total_lectures": total_lecs, "percent": round((done_lecs / total_lecs) * 100) if total_lecs else 0},
    }


# ---- Weekly Schedules (Section 13) ----
@router.get("/schedules")
def list_schedules(grade_id: int | None = Query(default=None)):
    where = ["1=1"]
    params: list[Any] = []
    if grade_id:
        where.append("ws.grade_id = ?")
        params.append(grade_id)
    with db_session() as conn:
        rows = dicts_from_rows(
            conn.execute(
                f"""
                SELECT ws.*, s.name AS subject_name, g.name AS grade_name, u.full_name AS teacher_name, sec.name AS section_name
                FROM weekly_schedules ws
                LEFT JOIN subjects s ON s.id = ws.subject_id
                LEFT JOIN grades g ON g.id = ws.grade_id
                LEFT JOIN users u ON u.id = ws.teacher_id
                LEFT JOIN sections sec ON sec.id = ws.section_id
                WHERE {' AND '.join(where)}
                ORDER BY ws.start_time
                """,
                params,
            ).fetchall()
        )
    return {"ok": True, "schedules": rows}


@router.post("/schedules")
def create_schedule(req: ScheduleIn, actor: dict = Depends(require_roles("general_director", "admin_supervisor", "teacher"))):
    with db_session() as conn:
        cur = conn.execute(
            "INSERT INTO weekly_schedules (grade_id, section_id, subject_id, teacher_id, day_of_week, start_time, end_time, room_or_link, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (req.grade_id, req.section_id, req.subject_id, req.teacher_id or actor["id"], req.day_of_week, req.start_time, req.end_time, req.room_or_link, req.notes),
        )
        conn.execute(
            "INSERT INTO notifications (role_target, grade_target, event_type, title, body, link_view) VALUES ('student', ?, 'schedule', 'تحديث الجدول الأسبوعي', ?, 'schedule')",
            (req.grade_id, f"تمت إضافة موعد يوم {req.day_of_week} الساعة {req.start_time}"),
        )
    return {"ok": True, "id": cur.lastrowid}


@router.get("/schedules/export")
def export_schedule_pdf(grade_id: int | None = Query(default=None)):
    data = list_schedules(grade_id)["schedules"]
    headers = ["اليوم", "من", "إلى", "المادة", "المدرس", "الصف", "الشعبة", "القاعة / الرابط"]
    rows = [[r["day_of_week"], r["start_time"], r["end_time"], r["subject_name"], r["teacher_name"], r["grade_name"], r["section_name"] or "الكل", r["room_or_link"]] for r in data]
    return HTMLResponse(content=build_printable_html_report("جدول المحاضرات الأسبوعي", "جدول رسمي قابل للطباعة والحفظ كملف PDF", headers, rows))


# ---- Live Broadcasts (Section 14) ----
@router.get("/live")
def list_live_sessions(grade_id: int | None = Query(default=None)):
    where = ["1=1"]
    params: list[Any] = []
    if grade_id:
        where.append("ls.grade_id = ?")
        params.append(grade_id)
    with db_session() as conn:
        rows = dicts_from_rows(
            conn.execute(
                f"""
                SELECT ls.*, s.name AS subject_name, g.name AS grade_name, u.full_name AS teacher_name,
                       (SELECT COUNT(*) FROM live_attendance la WHERE la.session_id = ls.id) AS attendance_count,
                       (SELECT COUNT(*) FROM live_questions lq WHERE lq.session_id = ls.id) AS questions_count
                FROM live_sessions ls
                LEFT JOIN subjects s ON s.id = ls.subject_id
                LEFT JOIN grades g ON g.id = ls.grade_id
                LEFT JOIN users u ON u.id = ls.teacher_id
                WHERE {' AND '.join(where)}
                ORDER BY ls.id DESC
                """,
                params,
            ).fetchall()
        )
    return {"ok": True, "sessions": rows}


@router.post("/live")
def create_live_session(req: LiveSessionIn, actor: dict = Depends(require_roles("general_director", "admin_supervisor", "teacher"))):
    code = "LIVE-" + secrets.token_hex(3).upper()
    with db_session() as conn:
        cur = conn.execute(
            "INSERT INTO live_sessions (subject_id, grade_id, teacher_id, title, scheduled_at, status, room_code, stream_url) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (req.subject_id, req.grade_id, actor["id"], req.title.strip(), req.scheduled_at, req.status, code, req.stream_url),
        )
        conn.execute(
            "INSERT INTO notifications (role_target, grade_target, event_type, title, body, link_view) VALUES ('student', ?, 'live', 'محاضرة بث مباشر', ?, 'live')",
            (req.grade_id, f"{req.title.strip()} — الموعد: {req.scheduled_at}"),
        )
    return {"ok": True, "id": cur.lastrowid, "room_code": code}


@router.post("/live/{session_id}/join")
def join_live_session(session_id: int, actor: dict = Depends(get_current_user)):
    with db_session() as conn:
        conn.execute("INSERT OR IGNORE INTO live_attendance (session_id, student_id) VALUES (?, ?)", (session_id, actor["id"]))
        qs = dicts_from_rows(
            conn.execute(
                "SELECT lq.*, u.full_name AS student_name FROM live_questions lq JOIN users u ON u.id = lq.student_id WHERE lq.session_id = ? ORDER BY lq.id DESC",
                (session_id,),
            ).fetchall()
        )
    return {"ok": True, "questions": qs}


@router.post("/live/{session_id}/questions")
def post_live_question(session_id: int, req: LiveQuestionIn, actor: dict = Depends(get_current_user)):
    with db_session() as conn:
        cur = conn.execute(
            "INSERT INTO live_questions (session_id, student_id, question_text) VALUES (?, ?, ?)",
            (session_id, actor["id"], req.question_text.strip()),
        )
    return {"ok": True, "id": cur.lastrowid}


@router.post("/live/{session_id}/recording")
async def upload_live_recording(
    session_id: int,
    recording: UploadFile = File(...),
    actor: dict = Depends(require_roles("general_director", "admin_supervisor", "teacher")),
):
    fname = f"live_rec_{session_id}_{secrets.token_hex(4)}.mp4"
    dest = RECORDINGS_DIR / fname
    data = await recording.read()
    dest.write_bytes(data)
    with db_session() as conn:
        sess = conn.execute("SELECT * FROM live_sessions WHERE id = ?", (session_id,)).fetchone()
        if not sess:
            raise HTTPException(status_code=404, detail="الجلسة غير موجودة")
        lec_id = conn.execute(
            "INSERT INTO lectures (subject_id, teacher_id, grade_id, academic_year, title, summary, status, allow_download) VALUES (?, ?, ?, ?, ?, ?, 'published', 1)",
            (sess["subject_id"], actor["id"], sess["grade_id"], DEFAULT_ACADEMIC_YEAR, f"تسجيل بث: {sess['title']}", "تسجيل مباشر منشور تلقائياً للمراجعة."),
        ).lastrowid
        conn.execute(
            "INSERT INTO videos (lecture_id, title, file_path, file_size_bytes, quality_label) VALUES (?, ?, ?, ?, '720p HD')",
            (lec_id, sess["title"], f"recordings/{fname}", len(data)),
        )
        conn.execute("UPDATE live_sessions SET status = 'ended', recording_file_path = ?, published_lecture_id = ? WHERE id = ?", (f"recordings/{fname}", lec_id, session_id))
    return {"ok": True, "published_lecture_id": lec_id}


# ---- Leaderboard & Certificates (Section 15) ----
@router.get("/leaderboard")
def get_leaderboard(grade_id: int | None = Query(default=None)):
    where = ["u.role = 'student'"]
    params: list[Any] = []
    if grade_id:
        where.append("sp.grade_id = ?")
        params.append(grade_id)
    with db_session() as conn:
        rows = dicts_from_rows(
            conn.execute(
                f"""
                SELECT u.id, u.full_name, sp.student_code, sp.points, g.name AS grade_name, sec.name AS section_name,
                       ROUND(COALESCE((SELECT AVG(gr.final_score) FROM grade_records gr WHERE gr.student_id = u.id), 0), 1) AS avg_score
                FROM users u
                JOIN student_profiles sp ON sp.user_id = u.id
                LEFT JOIN grades g ON g.id = sp.grade_id
                LEFT JOIN sections sec ON sec.id = sp.section_id
                WHERE {' AND '.join(where)}
                ORDER BY avg_score DESC, sp.points DESC
                LIMIT 25
                """,
                params,
            ).fetchall()
        )
    return {"ok": True, "leaderboard": rows}


@router.get("/certificates")
def list_certificates(actor: dict = Depends(get_current_user)):
    with db_session() as conn:
        if actor["role"] == "student":
            rows = dicts_from_rows(conn.execute("SELECT c.*, u.full_name AS student_name, g.name AS grade_name FROM certificates c JOIN users u ON u.id = c.student_id LEFT JOIN grades g ON g.id = c.grade_id WHERE c.student_id = ? ORDER BY c.id DESC", (actor["id"],)).fetchall())
        elif actor["role"] == "parent":
            rows = dicts_from_rows(conn.execute("SELECT c.*, u.full_name AS student_name, g.name AS grade_name FROM certificates c JOIN users u ON u.id = c.student_id LEFT JOIN grades g ON g.id = c.grade_id WHERE c.student_id IN (SELECT student_id FROM parent_student_links WHERE parent_id = ?) ORDER BY c.id DESC", (actor["id"],)).fetchall())
        else:
            rows = dicts_from_rows(conn.execute("SELECT c.*, u.full_name AS student_name, g.name AS grade_name FROM certificates c JOIN users u ON u.id = c.student_id LEFT JOIN grades g ON g.id = c.grade_id ORDER BY c.id DESC").fetchall())
    return {"ok": True, "certificates": rows}


@router.post("/certificates")
def issue_certificate(req: CertificateIn, actor: dict = Depends(require_roles("general_director", "admin_supervisor", "teacher"))):
    vcode = generate_verify_code()
    with db_session() as conn:
        cur = conn.execute(
            "INSERT INTO certificates (student_id, grade_id, subject_id, course_title, achievement_text, score_percent, verify_code, issued_by) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (req.student_id, req.grade_id, req.subject_id, req.course_title, req.achievement_text, req.score_percent, vcode, actor["id"]),
        )
        conn.execute(
            "INSERT INTO notifications (user_id, event_type, title, body, link_view) VALUES (?, 'certificate', 'تم إصدار شهادة إلكترونية لك', ?, 'certificates')",
            (req.student_id, f"{req.course_title} — رمز التحقق: {vcode}"),
        )
    return {"ok": True, "id": cur.lastrowid, "verify_code": vcode}


@router.get("/certificates/verify/{verify_code}")
def verify_certificate(verify_code: str):
    with db_session() as conn:
        cert = dict_from_row(
            conn.execute(
                """
                SELECT c.*, u.full_name AS student_name, sp.student_code, g.name AS grade_name
                FROM certificates c
                JOIN users u ON u.id = c.student_id
                LEFT JOIN student_profiles sp ON sp.user_id = c.student_id
                LEFT JOIN grades g ON g.id = c.grade_id
                WHERE c.verify_code = ?
                """,
                (verify_code.strip().upper(),),
            ).fetchone()
        )
    if not cert:
        raise HTTPException(status_code=404, detail="رمز التحقق غير موجود أو الشهادة غير صالحة")
    return {"ok": True, "valid": True, "platform_name": PLATFORM_NAME, "certificate": cert}


# ---- Subscriptions & Iraqi Payments (Section 16) ----
@router.get("/subscriptions")
def list_subscriptions(actor: dict = Depends(get_current_user)):
    with db_session() as conn:
        if actor["role"] == "student":
            subs = dicts_from_rows(conn.execute("SELECT sub.*, u.full_name AS student_name, g.name AS grade_name, s.name AS subject_name FROM subscriptions sub JOIN users u ON u.id = sub.student_id LEFT JOIN grades g ON g.id = sub.grade_id LEFT JOIN subjects s ON s.id = sub.subject_id WHERE sub.student_id = ? ORDER BY sub.id DESC", (actor["id"],)).fetchall())
            pays = dicts_from_rows(conn.execute("SELECT * FROM payments WHERE student_id = ? ORDER BY id DESC", (actor["id"],)).fetchall())
        else:
            subs = dicts_from_rows(conn.execute("SELECT sub.*, u.full_name AS student_name, g.name AS grade_name, s.name AS subject_name FROM subscriptions sub JOIN users u ON u.id = sub.student_id LEFT JOIN grades g ON g.id = sub.grade_id LEFT JOIN subjects s ON s.id = sub.subject_id ORDER BY sub.id DESC").fetchall())
            pays = dicts_from_rows(conn.execute("SELECT p.*, u.full_name AS student_name FROM payments p JOIN users u ON u.id = p.student_id ORDER BY p.id DESC").fetchall())
    return {"ok": True, "subscriptions": subs, "payments": pays}


@router.post("/subscriptions")
def create_subscription(req: SubscriptionIn, actor: dict = Depends(require_roles("general_director", "admin_supervisor"))):
    starts = datetime.now().strftime("%Y-%m-%d")
    expires = (datetime.now() + timedelta(days=req.duration_days)).strftime("%Y-%m-%d")
    ref = req.transaction_ref.strip() or f"{req.gateway.upper()}-{secrets.token_hex(4).upper()}"
    with db_session() as conn:
        sid = conn.execute(
            "INSERT INTO subscriptions (student_id, plan_type, grade_id, subject_id, amount_iqd, status, starts_at, expires_at) VALUES (?, ?, ?, ?, ?, 'active', ?, ?)",
            (req.student_id, req.plan_type, req.grade_id, req.subject_id, req.amount_iqd, starts, expires),
        ).lastrowid
        conn.execute(
            "INSERT INTO payments (subscription_id, student_id, amount_iqd, gateway, transaction_ref, status) VALUES (?, ?, ?, ?, ?, 'completed')",
            (sid, req.student_id, req.amount_iqd, req.gateway, ref),
        )
        conn.execute(
            "INSERT INTO notifications (user_id, event_type, title, body, link_view) VALUES (?, 'subscription', 'تم تفعيل اشتراكك بنجاح', ?, 'student')",
            (req.student_id, f"صالح لغاية {expires} — رقم العملية: {ref}"),
        )
    return {"ok": True, "subscription_id": sid, "transaction_ref": ref}


# ---- Notifications (Section 17) ----
@router.get("/notifications")
def list_notifications(actor: dict = Depends(get_current_user)):
    with db_session() as conn:
        rows = dicts_from_rows(
            conn.execute(
                """
                SELECT * FROM notifications
                WHERE user_id = ?
                   OR (role_target = ? AND (grade_target IS NULL OR grade_target = ?))
                   OR (role_target = '' AND user_id IS NULL)
                ORDER BY id DESC LIMIT 50
                """,
                (actor["id"], actor["role"], actor.get("grade_id") or -1),
            ).fetchall()
        )
    return {"ok": True, "notifications": rows}


@router.post("/notifications/{nid}/read")
def mark_notif_read(nid: int, actor: dict = Depends(get_current_user)):
    with db_session() as conn:
        conn.execute("UPDATE notifications SET is_read = 1 WHERE id = ?", (nid,))
    return {"ok": True}


@router.post("/notifications/broadcast")
def broadcast_notification(req: BroadcastNotifIn, actor: dict = Depends(require_roles("general_director", "admin_supervisor", "teacher"))):
    with db_session() as conn:
        conn.execute(
            "INSERT INTO notifications (role_target, grade_target, event_type, title, body) VALUES (?, ?, ?, ?, ?)",
            (req.role_target, req.grade_target, req.event_type, req.title.strip(), req.body.strip()),
        )
    return {"ok": True}


# ---- 11 Exportable Admin Reports (.xlsx & printable PDF) (Section 18) ----
@router.get("/reports/export")
def export_report(
    report_type: str = Query(...),
    format: str = Query(default="xlsx", pattern="^(xlsx|pdf)$"),
    actor: dict = Depends(require_roles("general_director", "admin_supervisor", "teacher")),
):
    with db_session() as conn:
        if report_type == "students":
            title = "تقرير الطلاب المسجلين"
            headers = ["الرمز", "الاسم الكامل", "المستخدم", "الصف", "الشعبة", "النقاط", "الباركود مفعل", "الحالة"]
            rs = conn.execute("SELECT sp.student_code, u.full_name, u.username, g.name, sec.name, sp.points, sp.qr_activated, u.is_active FROM users u LEFT JOIN student_profiles sp ON sp.user_id=u.id LEFT JOIN grades g ON g.id=sp.grade_id LEFT JOIN sections sec ON sec.id=sp.section_id WHERE u.role='student'").fetchall()
            rows = [[r[0], r[1], r[2], r[3], r[4], r[5], "نعم" if r[6] else "لا", "نشط" if r[7] else "موقوف"] for r in rs]
        elif report_type == "teachers":
            title = "تقرير المدرسين والكادر"
            headers = ["الاسم", "المستخدم", "التخصص", "الهاتف", "الحالة"]
            rs = conn.execute("SELECT u.full_name, u.username, tp.specialization, u.phone, u.is_active FROM users u LEFT JOIN teacher_profiles tp ON tp.user_id=u.id WHERE u.role='teacher'").fetchall()
            rows = [[r[0], r[1], r[2], r[3], "نشط" if r[4] else "موقوف"] for r in rs]
        elif report_type in ("lectures", "views", "downloads"):
            title = {"lectures": "تقرير المحاضرات", "views": "تقرير المشاهدات", "downloads": "تقرير التحميلات"}[report_type]
            headers = ["المحاضرة", "المادة", "الصف", "الحالة", "السماح بالتحميل", "المشاهدات", "التحميلات"]
            rs = conn.execute("SELECT l.title, s.name, g.name, l.status, l.allow_download, l.views_count, l.downloads_count FROM lectures l LEFT JOIN subjects s ON s.id=l.subject_id LEFT JOIN grades g ON g.id=l.grade_id ORDER BY l.views_count DESC").fetchall()
            rows = [[r[0], r[1], r[2], r[3], "نعم" if r[4] else "لا", r[5], r[6]] for r in rs]
        elif report_type == "results_grades":
            title = "تقرير النتائج والدرجات الشامل"
            headers = ["الرمز", "الطالب", "الصف", "المادة", "معدل ف1", "نصف السنة", "معدل ف2", "السعي", "النهائي", "الحالة"]
            rs = conn.execute("SELECT sp.student_code, u.full_name, g.name, s.name, gr.course1_avg, gr.midyear, gr.course2_avg, gr.annual_endeavor, gr.final_score, gr.grade_status FROM grade_records gr JOIN users u ON u.id=gr.student_id LEFT JOIN student_profiles sp ON sp.user_id=u.id LEFT JOIN grades g ON g.id=gr.grade_id LEFT JOIN subjects s ON s.id=gr.subject_id").fetchall()
            rows = [list(r) for r in rs]
        elif report_type == "homework":
            title = "تقرير الواجبات والتسليمات"
            headers = ["الواجب", "الطالب", "الدرجة", "الحالة", "تاريخ التسليم"]
            rs = conn.execute("SELECT h.title, u.full_name, hs.score, hs.status, hs.submitted_at FROM homework_submissions hs JOIN homework h ON h.id=hs.homework_id JOIN users u ON u.id=hs.student_id").fetchall()
            rows = [list(r) for r in rs]
        elif report_type == "subscriptions":
            title = "تقرير الاشتراكات والمدفوعات"
            headers = ["الطالب", "البوابة", "المبلغ (د.ع)", "رقم العملية", "الحالة", "التاريخ"]
            rs = conn.execute("SELECT u.full_name, p.gateway, p.amount_iqd, p.transaction_ref, p.status, p.paid_at FROM payments p JOIN users u ON u.id=p.student_id").fetchall()
            rows = [list(r) for r in rs]
        elif report_type == "ai_activity":
            title = "تقرير نشاط المساعد الذكي"
            headers = ["المستخدم", "نوع الإجراء", "مستند لمصدر", "التوكنات", "التكلفة ($)", "الوقت"]
            rs = conn.execute("SELECT u.full_name, m.action_mode, m.is_grounded, m.tokens_used, m.cost_usd, m.created_at FROM ai_messages m JOIN users u ON u.id=m.user_id WHERE m.role='assistant' ORDER BY m.id DESC").fetchall()
            rows = [[r[0], r[1], "نعم" if r[2] else "عامة", r[3], r[4], r[5]] for r in rs]
        elif report_type == "top_questions":
            title = "تقرير أكثر الأسئلة شيوعاً"
            headers = ["السؤال / عبارة البحث", "عدد المرات"]
            rs = conn.execute("SELECT query, COUNT(*) AS cnt FROM search_logs GROUP BY query ORDER BY cnt DESC LIMIT 50").fetchall()
            rows = [list(r) for r in rs]
        elif report_type == "top_searched_subjects":
            title = "تقرير أكثر المواد بحثاً"
            headers = ["المادة", "عدد عمليات البحث"]
            rs = conn.execute("SELECT COALESCE(s.name, 'عام'), COUNT(*) AS cnt FROM search_logs sl LEFT JOIN subjects s ON s.id=sl.subject_id GROUP BY sl.subject_id ORDER BY cnt DESC").fetchall()
            rows = [list(r) for r in rs]
        else:
            raise HTTPException(status_code=400, detail="نوع التقرير غير معروف")

    if format == "xlsx":
        return Response(
            content=build_excel_report(title, f"صادر عن {PLATFORM_NAME}", headers, rows),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="report_{report_type}.xlsx"'},
        )
    return HTMLResponse(content=build_printable_html_report(title, f"صادر عن {PLATFORM_NAME}", headers, rows))


# ---- Offline Sync Batch (Section 6 & 11.12) ----
@router.post("/sync/batch")
def sync_offline_batch(req: SyncBatchIn, actor: dict = Depends(get_current_user)):
    synced_progress = 0
    answered_questions = []
    with db_session() as conn:
        for item in req.watch_progress:
            lid = int(item.get("lecture_id", 0))
            if not lid:
                continue
            conn.execute(
                """
                INSERT INTO watch_logs (student_id, lecture_id, video_id, last_position_sec, progress_percent, completed, synced_from_offline, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, 1, datetime('now'))
                ON CONFLICT(student_id, lecture_id) DO UPDATE SET
                    last_position_sec = excluded.last_position_sec,
                    progress_percent = MAX(watch_logs.progress_percent, excluded.progress_percent),
                    completed = MAX(watch_logs.completed, excluded.completed),
                    synced_from_offline = 1,
                    updated_at = datetime('now')
                """,
                (actor["id"], lid, item.get("video_id"), float(item.get("last_position_sec", 0)), float(item.get("progress_percent", 0)), int(item.get("completed", 0))),
            )
            synced_progress += 1

    for qitem in req.queued_ai_questions:
        qtext = str(qitem.get("question", "")).strip()
        if qtext:
            ans = ask_smart_assistant(
                user=actor,
                question=qtext,
                grade_id=qitem.get("grade_id"),
                subject_id=qitem.get("subject_id"),
                action_mode=qitem.get("action_mode", "ask"),
                save_history=True,
            )
            if ans.get("ok"):
                answered_questions.append(ans)

    return {
        "ok": True,
        "synced_progress_count": synced_progress,
        "processed_ai_questions_count": len(answered_questions),
        "ai_answers": answered_questions,
    }


# ---- Backup & Restore (Section 9, 19, 24) ----
@router.get("/admin/backups")
def list_backups(actor: dict = Depends(require_roles("general_director"))):
    items = []
    for p in sorted(BACKUPS_DIR.glob("backup_*.zip"), reverse=True):
        items.append({"name": p.name, "size_bytes": p.stat().st_size, "created_at": datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")})
    return {"ok": True, "backups": items}


@router.post("/admin/backup/create")
def create_backup(actor: dict = Depends(require_roles("general_director"))):
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    zip_name = f"backup_{ts}.zip"
    zip_path = BACKUPS_DIR / zip_name
    snap_path = BACKUPS_DIR / f"snapshot_{ts}.db"

    # Safe online SQLite backup API
    src_conn = sqlite3.connect(str(DB_PATH))
    dst_conn = sqlite3.connect(str(snap_path))
    try:
        src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()

    manifest = {
        "platform": PLATFORM_NAME,
        "created_at": ts,
        "created_by": actor["username"],
        "db_size_bytes": snap_path.stat().st_size,
    }
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(snap_path, arcname="platform.db")
        zf.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
    snap_path.unlink(missing_ok=True)
    return {"ok": True, "backup_name": zip_name, "size_bytes": zip_path.stat().st_size, "download_url": f"/api/admin/backup/download/{zip_name}"}


@router.get("/admin/backup/download/{name}")
def download_backup(name: str, actor: dict = Depends(require_roles("general_director"))):
    safe = Path(name).name
    p = BACKUPS_DIR / safe
    if not p.exists():
        raise HTTPException(status_code=404, detail="النسخة الاحتياطية غير موجودة")
    return FileResponse(path=str(p), media_type="application/zip", filename=safe)


@router.post("/admin/backup/restore")
def restore_backup(backup_name: str = Query(...), actor: dict = Depends(require_roles("general_director"))):
    safe = Path(backup_name).name
    zip_path = BACKUPS_DIR / safe
    if not zip_path.exists():
        raise HTTPException(status_code=404, detail="ملف النسخة الاحتياطية غير موجود")
    tmp_db = BACKUPS_DIR / f"restore_tmp_{secrets.token_hex(4)}.db"
    with zipfile.ZipFile(zip_path, "r") as zf:
        if "platform.db" not in zf.namelist():
            raise HTTPException(status_code=400, detail="أرشيف النسخة الاحتياطية غير صالح")
        with zf.open("platform.db") as src, tmp_db.open("wb") as dst:
            shutil.copyfileobj(src, dst)

    # Restore via SQLite backup API into live database safely
    src_conn = sqlite3.connect(str(tmp_db))
    dst_conn = sqlite3.connect(str(DB_PATH))
    try:
        src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()
        tmp_db.unlink(missing_ok=True)
    return {"ok": True, "message": f"تمت استعادة النسخة الاحتياطية ({safe}) بنجاح."}
