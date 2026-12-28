"""Lectures, separate media storage, HTTP Range video streaming, video transcript search, watch progress, and student Q&A."""
from __future__ import annotations

import os
import re
import secrets
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

from backend.arabic_nlp import format_timestamp, normalize_arabic
from backend.config import DEFAULT_ACADEMIC_YEAR, IMAGES_DIR, PDFS_DIR, STORAGE_DIR, VIDEOS_DIR
from backend.database import db_session, dict_from_row, dicts_from_rows
from backend.rag_engine import index_pdf_file, index_text_source
from backend.security import get_current_user, get_optional_user, require_roles

router = APIRouter(prefix="/api", tags=["Lectures & Media"])


class LectureUpdateIn(BaseModel):
    title: str | None = None
    summary: str | None = None
    status: str | None = None
    scheduled_at: str | None = None
    allow_download: int | None = None
    access_tier: str | None = None
    offline_ttl_days: int | None = None


class WatchProgressIn(BaseModel):
    lecture_id: int
    video_id: int | None = None
    last_position_sec: float = 0
    progress_percent: float = 0
    completed: int = 0


class StudentQuestionIn(BaseModel):
    lecture_id: int | None = None
    subject_id: int | None = None
    question_text: str


class TeacherReplyIn(BaseModel):
    reply_text: str


def _safe_filename(orig: str, prefix: str) -> str:
    ext = Path(orig or "").suffix.lower()
    if ext not in (".mp4", ".webm", ".mov", ".mkv", ".pdf", ".png", ".jpg", ".jpeg", ".webp", ".doc", ".docx"):
        ext = ".bin"
    return f"{prefix}_{secrets.token_hex(6)}{ext}"


@router.get("/lectures")
def list_lectures(
    grade_id: int | None = Query(default=None),
    subject_id: int | None = Query(default=None),
    status: str | None = Query(default=None),
    actor: dict | None = Depends(get_optional_user),
):
    where = ["1=1"]
    params: list[Any] = []
    if grade_id:
        where.append("l.grade_id = ?")
        params.append(grade_id)
    if subject_id:
        where.append("l.subject_id = ?")
        params.append(subject_id)
    if status:
        where.append("l.status = ?")
        params.append(status)
    elif not actor or actor["role"] in ("student", "parent"):
        where.append("l.status = 'published'")

    with db_session() as conn:
        rows = dicts_from_rows(
            conn.execute(
                f"""
                SELECT l.*, s.name AS subject_name, g.name AS grade_name, ch.title AS chapter_title,
                       u.full_name AS teacher_name
                FROM lectures l
                LEFT JOIN subjects s ON s.id = l.subject_id
                LEFT JOIN grades g ON g.id = l.grade_id
                LEFT JOIN chapters ch ON ch.id = l.chapter_id
                LEFT JOIN users u ON u.id = l.teacher_id
                WHERE {' AND '.join(where)}
                ORDER BY l.id ASC
                """,
                params,
            ).fetchall()
        )
        for r in rows:
            r["videos"] = dicts_from_rows(
                conn.execute("SELECT id, lecture_id, title, poster_path, duration_sec, file_size_bytes, quality_label FROM videos WHERE lecture_id = ?", (r["id"],)).fetchall()
            )
            r["files"] = dicts_from_rows(
                conn.execute("SELECT id, lecture_id, file_type, title, file_size_bytes, page_count, downloads_count FROM files WHERE lecture_id = ?", (r["id"],)).fetchall()
            )
            r["transcript_count"] = conn.execute("SELECT COUNT(*) FROM video_transcripts WHERE lecture_id = ?", (r["id"],)).fetchone()[0]
            if actor and actor["role"] == "student":
                wl = dict_from_row(conn.execute("SELECT last_position_sec, progress_percent, completed FROM watch_logs WHERE student_id = ? AND lecture_id = ?", (actor["id"], r["id"])).fetchone())
                r["watch_progress"] = wl or {"last_position_sec": 0, "progress_percent": 0, "completed": 0}
    return {"ok": True, "lectures": rows}


@router.get("/lectures/{lecture_id}")
def get_lecture_detail(lecture_id: int, actor: dict | None = Depends(get_optional_user)):
    with db_session() as conn:
        lec = dict_from_row(
            conn.execute(
                """
                SELECT l.*, s.name AS subject_name, g.name AS grade_name, ch.title AS chapter_title, u.full_name AS teacher_name
                FROM lectures l
                LEFT JOIN subjects s ON s.id = l.subject_id
                LEFT JOIN grades g ON g.id = l.grade_id
                LEFT JOIN chapters ch ON ch.id = l.chapter_id
                LEFT JOIN users u ON u.id = l.teacher_id
                WHERE l.id = ?
                """,
                (lecture_id,),
            ).fetchone()
        )
        if not lec:
            raise HTTPException(status_code=404, detail="المحاضرة غير موجودة")
        conn.execute("UPDATE lectures SET views_count = views_count + 1 WHERE id = ?", (lecture_id,))
        lec["videos"] = dicts_from_rows(
            conn.execute("SELECT id, lecture_id, title, poster_path, duration_sec, file_size_bytes, quality_label FROM videos WHERE lecture_id = ?", (lecture_id,)).fetchall()
        )
        lec["files"] = dicts_from_rows(
            conn.execute("SELECT id, lecture_id, file_type, title, file_size_bytes, page_count, downloads_count FROM files WHERE lecture_id = ?", (lecture_id,)).fetchall()
        )
        lec["transcripts"] = dicts_from_rows(
            conn.execute("SELECT * FROM video_transcripts WHERE lecture_id = ? ORDER BY start_sec", (lecture_id,)).fetchall()
        )
        for tr in lec["transcripts"]:
            tr["timestamp_formatted"] = format_timestamp(tr["start_sec"])
        lec["questions"] = dicts_from_rows(
            conn.execute(
                """
                SELECT q.*, u.full_name AS student_name, tu.full_name AS replied_by_name
                FROM student_questions q
                JOIN users u ON u.id = q.student_id
                LEFT JOIN users tu ON tu.id = q.replied_by
                WHERE q.lecture_id = ? ORDER BY q.id DESC
                """,
                (lecture_id,),
            ).fetchall()
        )
        if actor and actor["role"] == "student":
            wl = dict_from_row(conn.execute("SELECT * FROM watch_logs WHERE student_id = ? AND lecture_id = ?", (actor["id"], lecture_id)).fetchone())
            lec["watch_progress"] = wl or {"last_position_sec": 0, "progress_percent": 0, "completed": 0}
    return {"ok": True, "lecture": lec}


@router.post("/lectures")
async def create_lecture(
    subject_id: int = Form(...),
    grade_id: int = Form(...),
    title: str = Form(...),
    summary: str = Form(""),
    chapter_id: int | None = Form(default=None),
    academic_year: str = Form(DEFAULT_ACADEMIC_YEAR),
    status: str = Form("published"),
    scheduled_at: str | None = Form(default=None),
    allow_download: int = Form(1),
    access_tier: str = Form("free"),
    offline_ttl_days: int = Form(30),
    video_file: UploadFile | None = File(default=None),
    pdf_file: UploadFile | None = File(default=None),
    image_file: UploadFile | None = File(default=None),
    actor: dict = Depends(require_roles("general_director", "admin_supervisor", "teacher")),
):
    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO lectures (subject_id, chapter_id, teacher_id, grade_id, academic_year, title, summary, status, scheduled_at, allow_download, access_tier, offline_ttl_days)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (subject_id, chapter_id, actor["id"], grade_id, academic_year, title.strip(), summary.strip(), status, scheduled_at, allow_download, access_tier, offline_ttl_days),
        )
        lec_id = cur.lastrowid

        # Broadcast notification for published lectures
        if status == "published":
            conn.execute(
                """
                INSERT INTO notifications (role_target, grade_target, event_type, title, body, link_view)
                VALUES ('student', ?, 'lecture', 'محاضرة جديدة', ?, 'lectures')
                """,
                (grade_id, f"تم نشر محاضرة: {title.strip()}"),
            )

        vid_id = None
        if video_file and video_file.filename:
            fname = _safe_filename(video_file.filename, f"lec{lec_id}")
            dest = VIDEOS_DIR / fname
            data = await video_file.read()
            dest.write_bytes(data)
            vc = conn.execute(
                "INSERT INTO videos (lecture_id, title, file_path, duration_sec, file_size_bytes, quality_label) VALUES (?, ?, ?, 0, ?, '720p HD')",
                (lec_id, title.strip(), f"videos/{fname}", len(data)),
            )
            vid_id = vc.lastrowid

        pdf_id = None
        pdf_dest = None
        if pdf_file and pdf_file.filename:
            fname = _safe_filename(pdf_file.filename, f"pdf{lec_id}")
            pdf_dest = PDFS_DIR / fname
            data = await pdf_file.read()
            pdf_dest.write_bytes(data)
            pc = conn.execute(
                "INSERT INTO files (lecture_id, subject_id, grade_id, file_type, title, file_path, file_size_bytes) VALUES (?, ?, ?, 'pdf', ?, ?, ?)",
                (lec_id, subject_id, grade_id, f"ملف: {title.strip()}", f"pdfs/{fname}", len(data)),
            )
            pdf_id = pc.lastrowid

        if image_file and image_file.filename:
            fname = _safe_filename(image_file.filename, f"img{lec_id}")
            img_dest = IMAGES_DIR / fname
            data = await image_file.read()
            img_dest.write_bytes(data)
            conn.execute(
                "INSERT INTO files (lecture_id, subject_id, grade_id, file_type, title, file_path, file_size_bytes) VALUES (?, ?, ?, 'image', ?, ?, ?)",
                (lec_id, subject_id, grade_id, f"صورة تعليمية: {title.strip()}", f"images/{fname}", len(data)),
            )

        # Auto-create RAG source for lecture summary
        src_lec = None
        if summary.strip():
            src_lec = conn.execute(
                "INSERT INTO ai_sources (title, source_type, grade_id, subject_id, academic_year, lecture_id) VALUES (?, 'lecture', ?, ?, ?, ?)",
                (f"ملخص محاضرة: {title.strip()}", grade_id, subject_id, academic_year, lec_id),
            ).lastrowid
        src_pdf = None
        if pdf_id and pdf_dest:
            src_pdf = conn.execute(
                "INSERT INTO ai_sources (title, source_type, grade_id, subject_id, academic_year, lecture_id, file_id) VALUES (?, 'pdf', ?, ?, ?, ?, ?)",
                (f"ملزمة/PDF: {title.strip()}", grade_id, subject_id, academic_year, lec_id, pdf_id),
            ).lastrowid

    if src_lec:
        index_text_source(src_lec, f"{title}\n{summary}", grade_id, subject_id, academic_year, heading=title.strip())
    if src_pdf and pdf_dest:
        pages, _ = index_pdf_file(src_pdf, pdf_dest, grade_id, subject_id, academic_year)
        with db_session() as conn:
            conn.execute("UPDATE files SET page_count = ? WHERE id = ?", (pages, pdf_id))

    return {"ok": True, "lecture_id": lec_id, "video_id": vid_id, "pdf_id": pdf_id}


@router.put("/lectures/{lecture_id}")
def update_lecture(lecture_id: int, req: LectureUpdateIn, actor: dict = Depends(require_roles("general_director", "admin_supervisor", "teacher"))):
    with db_session() as conn:
        if not conn.execute("SELECT 1 FROM lectures WHERE id = ?", (lecture_id,)).fetchone():
            raise HTTPException(status_code=404, detail="المحاضرة غير موجودة")
        for col, val in req.model_dump(exclude_none=True).items():
            conn.execute(f"UPDATE lectures SET {col} = ? WHERE id = ?", (val, lecture_id))
    return {"ok": True}


@router.delete("/lectures/{lecture_id}")
def delete_lecture(lecture_id: int, actor: dict = Depends(require_roles("general_director", "admin_supervisor", "teacher"))):
    with db_session() as conn:
        conn.execute("DELETE FROM lectures WHERE id = ?", (lecture_id,))
    return {"ok": True}


# ---- HTTP Range Video Streaming & File Downloads (Separate Storage) ----
@router.get("/media/video/{video_id}")
def stream_video(
    video_id: int,
    request: Request,
    download: int = Query(default=0),
    quality: str = Query(default="720p"),
):
    with db_session() as conn:
        vid = dict_from_row(
            conn.execute(
                """
                SELECT v.*, l.allow_download, l.id AS lid
                FROM videos v JOIN lectures l ON l.id = v.lecture_id
                WHERE v.id = ?
                """,
                (video_id,),
            ).fetchone()
        )
        if not vid:
            raise HTTPException(status_code=404, detail="الفيديو غير موجود")
        if download and not vid["allow_download"]:
            raise HTTPException(status_code=403, detail="التحميل غير مسموح لهذه المحاضرة")
        if download:
            conn.execute("UPDATE lectures SET downloads_count = downloads_count + 1 WHERE id = ?", (vid["lid"],))

    full_path = STORAGE_DIR / vid["file_path"]
    if not full_path.exists():
        raise HTTPException(status_code=404, detail="ملف الفيديو غير موجود على وحدة التخزين")

    file_size = full_path.stat().st_size
    range_header = request.headers.get("range")
    headers = {
        "Accept-Ranges": "bytes",
        "X-Quality-Selected": quality,
    }
    if download:
        headers["Content-Disposition"] = f'attachment; filename="lecture_{video_id}.mp4"'

    if range_header:
        m = re.match(r"bytes=(\d*)-(\d*)", range_header)
        if not m:
            raise HTTPException(status_code=416, detail="Invalid Range header")
        start = int(m.group(1)) if m.group(1) else 0
        end = int(m.group(2)) if m.group(2) else file_size - 1
        end = min(end, file_size - 1)
        if start > end or start >= file_size:
            raise HTTPException(status_code=416, detail="Requested Range Not Satisfiable")
        chunk_len = end - start + 1

        def iter_file(path: Path, s: int, length: int):
            with path.open("rb") as f:
                f.seek(s)
                remaining = length
                while remaining > 0:
                    data = f.read(min(1024 * 256, remaining))
                    if not data:
                        break
                    remaining -= len(data)
                    yield data

        headers["Content-Range"] = f"bytes {start}-{end}/{file_size}"
        headers["Content-Length"] = str(chunk_len)
        return StreamingResponse(iter_file(full_path, start, chunk_len), status_code=206, media_type="video/mp4", headers=headers)

    headers["Content-Length"] = str(file_size)
    return FileResponse(path=str(full_path), media_type="video/mp4", headers=headers)


@router.get("/media/file/{file_id}")
def get_media_file(file_id: int, download: int = Query(default=0)):
    with db_session() as conn:
        f = dict_from_row(conn.execute("SELECT * FROM files WHERE id = ?", (file_id,)).fetchone())
        if not f:
            raise HTTPException(status_code=404, detail="الملف غير موجود")
        if download:
            conn.execute("UPDATE files SET downloads_count = downloads_count + 1 WHERE id = ?", (file_id,))
            if f["lecture_id"]:
                conn.execute("UPDATE lectures SET downloads_count = downloads_count + 1 WHERE id = ?", (f["lecture_id"],))

    full_path = STORAGE_DIR / f["file_path"]
    if not full_path.exists():
        raise HTTPException(status_code=404, detail="الملف غير متوفر على التخزين")
    ext = full_path.suffix.lower()
    mime = {
        ".pdf": "application/pdf",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }.get(ext, "application/octet-stream")
    disp = "attachment" if download else "inline"
    return FileResponse(
        path=str(full_path),
        media_type=mime,
        headers={"Content-Disposition": f'{disp}; filename="file_{file_id}{ext}"'},
    )


@router.get("/media/image/{filename}")
def serve_storage_image(filename: str):
    safe = Path(filename).name
    p = IMAGES_DIR / safe
    if not p.exists():
        raise HTTPException(status_code=404, detail="الصورة غير موجودة")
    return FileResponse(path=str(p))


@router.get("/videos/search")
def search_inside_videos(q: str = Query(...), grade_id: int | None = Query(default=None)):
    norm_q = normalize_arabic(q)
    tokens = [t for t in norm_q.split() if len(t) >= 2]
    if not tokens:
        return {"ok": True, "matches": []}

    with db_session() as conn:
        where = ["1=1"]
        params: list[Any] = []
        if grade_id:
            where.append("l.grade_id = ?")
            params.append(grade_id)
        rows = dicts_from_rows(
            conn.execute(
                f"""
                SELECT vt.*, l.title AS lecture_title, l.grade_id, l.subject_id, s.name AS subject_name, v.duration_sec
                FROM video_transcripts vt
                JOIN lectures l ON l.id = vt.lecture_id
                JOIN videos v ON v.id = vt.video_id
                JOIN subjects s ON s.id = l.subject_id
                WHERE {' AND '.join(where)}
                """,
                params,
            ).fetchall()
        )
    matches = []
    for r in rows:
        hay = normalize_arabic(f"{r['chapter_title']} {r['transcript_text']}", False)
        hits = sum(1 for t in tokens if t in hay)
        if hits > 0:
            matches.append(
                {
                    "video_id": r["video_id"],
                    "lecture_id": r["lecture_id"],
                    "lecture_title": r["lecture_title"],
                    "subject_name": r["subject_name"],
                    "chapter_title": r["chapter_title"],
                    "start_sec": r["start_sec"],
                    "end_sec": r["end_sec"],
                    "timestamp_formatted": format_timestamp(r["start_sec"]),
                    "snippet": r["transcript_text"][:220],
                    "score": hits,
                }
            )
    matches.sort(key=lambda x: x["score"], reverse=True)
    return {"ok": True, "query": q, "matches": matches[:20]}


@router.post("/watch-progress")
def save_watch_progress(req: WatchProgressIn, actor: dict = Depends(get_current_user)):
    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO watch_logs (student_id, lecture_id, video_id, last_position_sec, progress_percent, completed, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
            ON CONFLICT(student_id, lecture_id) DO UPDATE SET
                last_position_sec = excluded.last_position_sec,
                progress_percent = MAX(watch_logs.progress_percent, excluded.progress_percent),
                completed = MAX(watch_logs.completed, excluded.completed),
                updated_at = datetime('now')
            """,
            (actor["id"], req.lecture_id, req.video_id, req.last_position_sec, req.progress_percent, req.completed),
        )
    return {"ok": True}


@router.post("/questions")
def ask_teacher_question(req: StudentQuestionIn, actor: dict = Depends(get_current_user)):
    with db_session() as conn:
        cur = conn.execute(
            "INSERT INTO student_questions (student_id, lecture_id, subject_id, question_text) VALUES (?, ?, ?, ?)",
            (actor["id"], req.lecture_id, req.subject_id, req.question_text.strip()),
        )
        conn.execute(
            "INSERT INTO notifications (role_target, event_type, title, body, link_view) VALUES ('teacher', 'question', 'سؤال جديد من طالب', ?, 'teacher')",
            (req.question_text.strip()[:120],),
        )
    return {"ok": True, "id": cur.lastrowid}


@router.get("/questions")
def list_teacher_questions(actor: dict = Depends(get_current_user)):
    with db_session() as conn:
        if actor["role"] == "student":
            rows = dicts_from_rows(
                conn.execute(
                    """
                    SELECT q.*, l.title AS lecture_title, s.name AS subject_name, u.full_name AS student_name
                    FROM student_questions q
                    LEFT JOIN lectures l ON l.id = q.lecture_id
                    LEFT JOIN subjects s ON s.id = q.subject_id
                    JOIN users u ON u.id = q.student_id
                    WHERE q.student_id = ? ORDER BY q.id DESC
                    """,
                    (actor["id"],),
                ).fetchall()
            )
        else:
            rows = dicts_from_rows(
                conn.execute(
                    """
                    SELECT q.*, l.title AS lecture_title, s.name AS subject_name, u.full_name AS student_name
                    FROM student_questions q
                    LEFT JOIN lectures l ON l.id = q.lecture_id
                    LEFT JOIN subjects s ON s.id = q.subject_id
                    JOIN users u ON u.id = q.student_id
                    ORDER BY q.id DESC LIMIT 100
                    """
                ).fetchall()
            )
    return {"ok": True, "questions": rows}


@router.post("/questions/{qid}/reply")
def reply_teacher_question(qid: int, req: TeacherReplyIn, actor: dict = Depends(require_roles("general_director", "admin_supervisor", "teacher"))):
    with db_session() as conn:
        q = conn.execute("SELECT student_id, question_text FROM student_questions WHERE id = ?", (qid,)).fetchone()
        if not q:
            raise HTTPException(status_code=404, detail="السؤال غير موجود")
        conn.execute(
            "UPDATE student_questions SET teacher_reply = ?, replied_by = ?, replied_at = datetime('now') WHERE id = ?",
            (req.reply_text.strip(), actor["id"], qid),
        )
        conn.execute(
            "INSERT INTO notifications (user_id, event_type, title, body, link_view) VALUES (?, 'reply', 'تم الرد على سؤالك', ?, 'lectures')",
            (q["student_id"], req.reply_text.strip()[:120]),
        )
    return {"ok": True}
