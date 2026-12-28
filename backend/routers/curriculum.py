"""Dynamic Iraqi curriculum router: Academic Years, Stages, Grades, Sections, Subjects, Chapters."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from backend.config import DEFAULT_ACADEMIC_YEAR
from backend.database import db_session, dicts_from_rows
from backend.security import require_roles

router = APIRouter(prefix="/api/curriculum", tags=["Curriculum"])


class StageIn(BaseModel):
    name: str
    sort_order: int = 10
    ai_enabled: int = 1


class GradeIn(BaseModel):
    stage_id: int
    name: str
    branch: str = ""
    sort_order: int = 10
    ai_enabled: int = 1


class SectionIn(BaseModel):
    grade_id: int
    name: str


class SubjectIn(BaseModel):
    grade_id: int
    teacher_id: int | None = None
    name: str
    code: str = ""
    academic_year: str = DEFAULT_ACADEMIC_YEAR
    description: str = ""
    is_ai_enabled: int = 1


class ChapterIn(BaseModel):
    subject_id: int
    title: str
    sort_order: int = 1


class YearIn(BaseModel):
    name: str
    is_current: int = 0


@router.get("/tree")
def get_curriculum_tree():
    with db_session() as conn:
        years = dicts_from_rows(conn.execute("SELECT * FROM academic_years ORDER BY is_current DESC, id DESC").fetchall())
        stages = dicts_from_rows(conn.execute("SELECT * FROM stages ORDER BY sort_order, id").fetchall())
        grades = dicts_from_rows(conn.execute("SELECT * FROM grades ORDER BY stage_id, sort_order, id").fetchall())
        sections = dicts_from_rows(conn.execute("SELECT * FROM sections ORDER BY grade_id, name").fetchall())
        subjects = dicts_from_rows(
            conn.execute(
                """
                SELECT s.*, u.full_name AS teacher_name, g.name AS grade_name
                FROM subjects s
                LEFT JOIN users u ON u.id = s.teacher_id
                LEFT JOIN grades g ON g.id = s.grade_id
                ORDER BY s.grade_id, s.sort_order, s.id
                """
            ).fetchall()
        )
        chapters = dicts_from_rows(conn.execute("SELECT * FROM chapters ORDER BY subject_id, sort_order, id").fetchall())
    return {
        "ok": True,
        "academic_years": years,
        "stages": stages,
        "grades": grades,
        "sections": sections,
        "subjects": subjects,
        "chapters": chapters,
    }


@router.get("/subjects")
def list_subjects(grade_id: int | None = Query(default=None)):
    with db_session() as conn:
        if grade_id:
            rows = dicts_from_rows(
                conn.execute(
                    """
                    SELECT s.*, u.full_name AS teacher_name, g.name AS grade_name,
                           (SELECT COUNT(*) FROM lectures l WHERE l.subject_id = s.id AND l.status = 'published') AS lectures_count
                    FROM subjects s
                    LEFT JOIN users u ON u.id = s.teacher_id
                    LEFT JOIN grades g ON g.id = s.grade_id
                    WHERE s.grade_id = ?
                    ORDER BY s.sort_order, s.id
                    """,
                    (grade_id,),
                ).fetchall()
            )
        else:
            rows = dicts_from_rows(
                conn.execute(
                    """
                    SELECT s.*, u.full_name AS teacher_name, g.name AS grade_name,
                           (SELECT COUNT(*) FROM lectures l WHERE l.subject_id = s.id AND l.status = 'published') AS lectures_count
                    FROM subjects s
                    LEFT JOIN users u ON u.id = s.teacher_id
                    LEFT JOIN grades g ON g.id = s.grade_id
                    ORDER BY s.grade_id, s.sort_order, s.id
                    """
                ).fetchall()
            )
    return {"ok": True, "subjects": rows}


@router.post("/years")
def create_year(req: YearIn, actor: dict = Depends(require_roles("general_director", "admin_supervisor"))):
    with db_session() as conn:
        if req.is_current:
            conn.execute("UPDATE academic_years SET is_current = 0")
        cur = conn.execute("INSERT INTO academic_years (name, is_current) VALUES (?, ?)", (req.name.strip(), req.is_current))
    return {"ok": True, "id": cur.lastrowid}


@router.post("/stages")
def create_stage(req: StageIn, actor: dict = Depends(require_roles("general_director", "admin_supervisor"))):
    with db_session() as conn:
        cur = conn.execute(
            "INSERT INTO stages (name, sort_order, ai_enabled) VALUES (?, ?, ?)",
            (req.name.strip(), req.sort_order, req.ai_enabled),
        )
    return {"ok": True, "id": cur.lastrowid}


@router.post("/grades")
def create_grade(req: GradeIn, actor: dict = Depends(require_roles("general_director", "admin_supervisor"))):
    with db_session() as conn:
        cur = conn.execute(
            "INSERT INTO grades (stage_id, name, branch, sort_order, ai_enabled) VALUES (?, ?, ?, ?, ?)",
            (req.stage_id, req.name.strip(), req.branch.strip(), req.sort_order, req.ai_enabled),
        )
        gid = cur.lastrowid
        conn.execute("INSERT INTO sections (grade_id, name) VALUES (?, 'أ')", (gid,))
    return {"ok": True, "id": gid}


@router.post("/sections")
def create_section(req: SectionIn, actor: dict = Depends(require_roles("general_director", "admin_supervisor"))):
    with db_session() as conn:
        cur = conn.execute("INSERT INTO sections (grade_id, name) VALUES (?, ?)", (req.grade_id, req.name.strip()))
    return {"ok": True, "id": cur.lastrowid}


@router.post("/subjects")
def create_subject(req: SubjectIn, actor: dict = Depends(require_roles("general_director", "admin_supervisor", "teacher"))):
    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO subjects (grade_id, teacher_id, name, code, academic_year, description, is_ai_enabled)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (req.grade_id, req.teacher_id or actor["id"], req.name.strip(), req.code, req.academic_year, req.description, req.is_ai_enabled),
        )
    return {"ok": True, "id": cur.lastrowid}


@router.post("/chapters")
def create_chapter(req: ChapterIn, actor: dict = Depends(require_roles("general_director", "admin_supervisor", "teacher"))):
    with db_session() as conn:
        cur = conn.execute(
            "INSERT INTO chapters (subject_id, title, sort_order) VALUES (?, ?, ?)",
            (req.subject_id, req.title.strip(), req.sort_order),
        )
    return {"ok": True, "id": cur.lastrowid}


@router.delete("/subjects/{subject_id}")
def delete_subject(subject_id: int, actor: dict = Depends(require_roles("general_director", "admin_supervisor"))):
    with db_session() as conn:
        conn.execute("DELETE FROM subjects WHERE id = ?", (subject_id,))
    return {"ok": True}
