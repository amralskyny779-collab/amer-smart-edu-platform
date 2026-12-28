"""Export clean SQLite platform state + all RAG chunks into frontend/data/seed-pack.js for GitHub Pages & Android APK offline mode."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DB_PATH = BASE / "data" / "platform.db"
OUT_JS = BASE / "frontend" / "data" / "seed-pack.js"
LIVE_FULL_MP4 = "https://amralskyny779-collab.github.io/arabic-lessons-amer-abdullah/al_fail_4th_scientific_720p.mp4"


def rows(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> list[dict]:
    cur = conn.execute(sql, params)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def main() -> None:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row

    # Exclude temporary test records so students see a pristine authentic Iraqi platform
    users = rows(
        conn,
        """
        SELECT id, username, full_name, phone, email, role, is_active, avatar_url, created_at
        FROM users
        WHERE username NOT LIKE 'test_%' AND username NOT LIKE 'temp_%'
        ORDER BY id
        """,
    )
    user_ids = {u["id"] for u in users}

    # Include known demo plain passwords/pins strictly as SHA-less client-side demo check map ONLY for public demo sandbox accounts
    demo_auth_map = {
        "amer": {"pw": "Amer@2027", "pin": "123456"},
        "supervisor": {"pw": "Super@2027", "pin": "123456"},
        "teacher_ar": {"pw": "Teacher@2027", "pin": "123456"},
        "teacher_math": {"pw": "Teacher@2027", "pin": "123456"},
        "teacher_phys": {"pw": "Teacher@2027", "pin": "123456"},
        "student1": {"pw": "Student@2027", "pin": "123456"},
        "student2": {"pw": "Student@2027", "pin": "234567"},
        "student3": {"pw": "Student@2027", "pin": "345678"},
        "student4": {"pw": "Student@2027", "pin": "456789"},
        "parent1": {"pw": "Parent@2027", "pin": "123456"},
        "student_p1": {"pw": "Student@2027", "pin": "123456"},
        "student_m3": {"pw": "Student@2027", "pin": "123456"},
    }

    student_profiles = [r for r in rows(conn, "SELECT * FROM student_profiles") if r["user_id"] in user_ids]
    teacher_profiles = [r for r in rows(conn, "SELECT * FROM teacher_profiles") if r["user_id"] in user_ids]
    parent_links = [r for r in rows(conn, "SELECT * FROM parent_student_links") if r["parent_id"] in user_ids and r["student_id"] in user_ids]

    videos = rows(conn, "SELECT id, lecture_id, title, file_path, poster_path, duration_sec, file_size_bytes, quality_label FROM videos ORDER BY id")
    for v in videos:
        fp = v.get("file_path") or ""
        if "al_fail_full_720p.mp4" in fp:
            v["standalone_url"] = LIVE_FULL_MP4
            v["fallback_url"] = "./media/al_fail_part1.mp4"
        elif "al_fail_part" in fp:
            v["standalone_url"] = "./media/" + Path(fp).name
        else:
            v["standalone_url"] = LIVE_FULL_MP4
        v["poster_url"] = "./media/al_fail_poster.jpg"

    files = rows(conn, "SELECT * FROM files ORDER BY id")
    for f in files:
        fp = f.get("file_path") or ""
        if "malzama_arabic_4th_amer.pdf" in fp:
            f["standalone_url"] = "./media/malzama_arabic_4th_amer.pdf"
        else:
            f["standalone_url"] = "./media/malzama_arabic_4th_amer.pdf"

    lectures = rows(conn, "SELECT * FROM lectures WHERE title NOT LIKE 'محاضرة تجريبية%' ORDER BY id")
    lec_ids = {l["id"] for l in lectures}
    videos = [v for v in videos if v["lecture_id"] in lec_ids]
    video_transcripts = [vt for vt in rows(conn, "SELECT * FROM video_transcripts ORDER BY start_sec") if vt["lecture_id"] in lec_ids]

    ai_sources = [s for s in rows(conn, "SELECT * FROM ai_sources ORDER BY id") if "تجريبية" not in (s.get("title") or "")]
    src_ids = {s["id"] for s in ai_sources}
    rag_chunks = [
        {
            "id": r["id"],
            "source_id": r["source_id"],
            "grade_id": r["grade_id"],
            "subject_id": r["subject_id"],
            "academic_year": r["academic_year"],
            "page_number": r["page_number"],
            "timestamp_sec": r["timestamp_sec"],
            "heading": r["heading"],
            "content": (r["content"] or "")[:750],
        }
        for r in rows(conn, "SELECT * FROM rag_chunks ORDER BY id")
        if r["source_id"] in src_ids
    ]

    exams = [e for e in rows(conn, "SELECT * FROM exams WHERE title NOT LIKE 'اختبار شامل%' ORDER BY id")]
    exam_ids = {e["id"] for e in exams}
    exam_questions = [q for q in rows(conn, "SELECT * FROM exam_questions ORDER BY exam_id, sort_order") if q["exam_id"] in exam_ids]
    exam_attempts = [a for a in rows(conn, "SELECT * FROM exam_attempts ORDER BY id") if a["exam_id"] in exam_ids and a["student_id"] in user_ids]

    pack = {
        "platform": {
            "name": "منصة الأستاذ عامر السكيني التعليمية الذكية",
            "slogan": "العلم يصنع المستقبل",
            "owner": "الأستاذ عامر السكيني",
            "phone": "07816664566",
            "public_url": "https://amralskyny779-collab.github.io/amer-smart-edu-platform/",
            "apk_url": "./downloads/amer-smart-edu-platform.apk",
        },
        "demo_auth_map": demo_auth_map,
        "academic_years": rows(conn, "SELECT * FROM academic_years ORDER BY is_current DESC, id DESC"),
        "stages": rows(conn, "SELECT * FROM stages ORDER BY sort_order, id"),
        "grades": rows(conn, "SELECT * FROM grades ORDER BY stage_id, sort_order, id"),
        "sections": [s for s in rows(conn, "SELECT * FROM sections ORDER BY grade_id, name") if not s["name"].startswith("ت")],
        "subjects": [s for s in rows(conn, "SELECT * FROM subjects ORDER BY grade_id, sort_order, id") if "اختبارية" not in (s.get("name") or "")],
        "chapters": [c for c in rows(conn, "SELECT * FROM chapters ORDER BY subject_id, sort_order, id") if "اختبار" not in (c.get("title") or "")],
        "users": users,
        "student_profiles": student_profiles,
        "teacher_profiles": teacher_profiles,
        "parent_student_links": parent_links,
        "lectures": lectures,
        "videos": videos,
        "video_transcripts": video_transcripts,
        "files": files,
        "watch_logs": [w for w in rows(conn, "SELECT * FROM watch_logs") if w["student_id"] in user_ids],
        "homework": rows(conn, "SELECT * FROM homework ORDER BY id DESC"),
        "homework_submissions": [h for h in rows(conn, "SELECT * FROM homework_submissions") if h["student_id"] in user_ids],
        "exams": exams,
        "exam_questions": exam_questions,
        "exam_attempts": exam_attempts,
        "grade_records": [g for g in rows(conn, "SELECT * FROM grade_records") if g["student_id"] in user_ids],
        "student_questions": [q for q in rows(conn, "SELECT * FROM student_questions ORDER BY id DESC") if q["student_id"] in user_ids],
        "weekly_schedules": rows(conn, "SELECT * FROM weekly_schedules ORDER BY start_time"),
        "live_sessions": rows(conn, "SELECT * FROM live_sessions ORDER BY id DESC"),
        "live_questions": rows(conn, "SELECT * FROM live_questions ORDER BY id DESC"),
        "certificates": [c for c in rows(conn, "SELECT * FROM certificates ORDER BY id DESC") if c["student_id"] in user_ids],
        "subscriptions": [s for s in rows(conn, "SELECT * FROM subscriptions ORDER BY id DESC") if s["student_id"] in user_ids],
        "payments": [p for p in rows(conn, "SELECT * FROM payments ORDER BY id DESC") if p["student_id"] in user_ids],
        "notifications": rows(conn, "SELECT * FROM notifications ORDER BY id DESC LIMIT 30"),
        "ai_sources": ai_sources,
        "rag_chunks": rag_chunks,
    }

    OUT_JS.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(pack, ensure_ascii=False, separators=(",", ":"))
    OUT_JS.write_text(f"window.AMER_SEED_PACK = {payload};\n", encoding="utf-8")
    conn.close()
    print(f"Exported {OUT_JS} ({OUT_JS.stat().st_size / 1024:.1f} KB) with {len(rag_chunks)} RAG chunks, {len(lectures)} lectures, {len(users)} users.")


if __name__ == "__main__":
    main()
