"""Authentication, user management, secure QR barcode system, device control, and auth logs."""
from __future__ import annotations

import io
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import qrcode
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, Response, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from backend.config import DEFAULT_ACADEMIC_YEAR, PLATFORM_NAME
from backend.database import db_session, dict_from_row, dicts_from_rows
from backend.security import (
    create_access_token,
    generate_qr_token,
    get_current_user,
    hash_secret,
    require_roles,
    verify_secret,
)

router = APIRouter(prefix="/api", tags=["Auth & QR"])


class LoginRequest(BaseModel):
    username: str
    password: str
    device_fingerprint: str = "web-default-device"
    device_name: str = "متصفح الويب"


class QRLoginRequest(BaseModel):
    qr_payload: str
    secret: str  # PIN or Password — QR alone is NEVER sufficient
    device_fingerprint: str = "mobile-qr-device"
    device_name: str = "هاتف الطالب (QR)"


class RegisterStudentRequest(BaseModel):
    username: str
    full_name: str
    password: str
    pin: str = "123456"
    phone: str = ""
    email: str = ""
    grade_id: int | None = None
    section_id: int | None = None
    academic_year: str = DEFAULT_ACADEMIC_YEAR


class CreateUserRequest(BaseModel):
    username: str
    full_name: str
    password: str
    role: str
    phone: str = ""
    email: str = ""
    pin: str = "123456"
    specialization: str = ""
    bio: str = ""
    grade_id: int | None = None
    section_id: int | None = None
    academic_year: str = DEFAULT_ACADEMIC_YEAR


class UpdateUserRequest(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    email: str | None = None
    is_active: int | None = None
    password: str | None = None
    pin: str | None = None
    grade_id: int | None = None
    section_id: int | None = None
    specialization: str | None = None


def _log_auth(conn, user_id: int | None, username_attempt: str, method: str, dfp: str, ip: str, success: bool, reason: str = "") -> None:
    conn.execute(
        """
        INSERT INTO auth_logs (user_id, username_attempt, login_method, device_fingerprint, ip_address, success, reason)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (user_id, username_attempt, method, dfp, ip, 1 if success else 0, reason),
    )


def _register_or_check_device(conn, user_id: int, role: str, dfp: str, device_name: str, ua: str, ip: str) -> tuple[bool, str]:
    existing = conn.execute(
        "SELECT id, is_authorized FROM user_devices WHERE user_id = ? AND device_fingerprint = ?",
        (user_id, dfp),
    ).fetchone()
    if existing:
        if existing["is_authorized"] == 0:
            return False, "تم حظر هذا الجهاز من قبل الإدارة. يرجى التواصل مع الدعم."
        conn.execute(
            "UPDATE user_devices SET last_seen_at = datetime('now'), device_name = ?, ip_address = ? WHERE id = ?",
            (device_name or "جهاز مسجل", ip, existing["id"]),
        )
        return True, ""

    if role == "student":
        sp = conn.execute("SELECT max_devices FROM student_profiles WHERE user_id = ?", (user_id,)).fetchone()
        max_dev = sp["max_devices"] if sp else 3
        active_cnt = conn.execute(
            "SELECT COUNT(*) FROM user_devices WHERE user_id = ? AND is_authorized = 1", (user_id,)
        ).fetchone()[0]
        if active_cnt >= max_dev:
            return False, f"تجاوزت الحد الأقصى للأجهزة المصرح بها ({max_dev}). يرجى إزالة جهاز قديم من الإعدادات."

    conn.execute(
        """
        INSERT INTO user_devices (user_id, device_fingerprint, device_name, user_agent, ip_address, is_authorized)
        VALUES (?, ?, ?, ?, ?, 1)
        """,
        (user_id, dfp, device_name or "جهاز جديد", ua[:200], ip),
    )
    return True, ""


def _parse_qr_payload(raw_payload: str) -> tuple[str, int | None]:
    txt = (raw_payload or "").strip()
    if txt.startswith("AMERQR|"):
        parts = txt.split("|")
        ver = None
        tok = parts[-1].strip()
        for p in parts:
            if p.startswith("v") and p[1:].isdigit():
                ver = int(p[1:])
        return tok, ver
    return txt, None


def _public_user_dict(conn, user_id: int) -> dict[str, Any] | None:
    return dict_from_row(
        conn.execute(
            """
            SELECT u.id, u.username, u.full_name, u.phone, u.email, u.role, u.is_active, u.avatar_url, u.created_at,
                   sp.student_code, sp.stage_id, sp.grade_id, sp.section_id, sp.academic_year,
                   sp.qr_token, sp.qr_version, sp.qr_activated, sp.max_devices, sp.points,
                   g.name AS grade_name, st.name AS stage_name, sec.name AS section_name,
                   tp.specialization, tp.bio
            FROM users u
            LEFT JOIN student_profiles sp ON sp.user_id = u.id
            LEFT JOIN grades g ON g.id = sp.grade_id
            LEFT JOIN stages st ON st.id = sp.stage_id
            LEFT JOIN sections sec ON sec.id = sp.section_id
            LEFT JOIN teacher_profiles tp ON tp.user_id = u.id
            WHERE u.id = ?
            """,
            (user_id,),
        ).fetchone()
    )


@router.post("/auth/login")
def login(req: LoginRequest, request: Request, response: Response):
    ip = request.client.host if request.client else ""
    ua = request.headers.get("User-Agent", "")
    ident = req.username.strip()

    with db_session() as conn:
        row = conn.execute(
            """
            SELECT u.* FROM users u
            LEFT JOIN student_profiles sp ON sp.user_id = u.id
            WHERE u.username = ? OR sp.student_code = ? OR u.email = ?
            LIMIT 1
            """,
            (ident, ident, ident),
        ).fetchone()

        if not row or not verify_secret(req.password, row["password_hash"]):
            _log_auth(conn, row["id"] if row else None, ident, "password", req.device_fingerprint, ip, False, "بيانات الدخول غير صحيحة")
            raise HTTPException(status_code=401, detail="اسم المستخدم أو كلمة المرور غير صحيحة")

        if not row["is_active"]:
            _log_auth(conn, row["id"], ident, "password", req.device_fingerprint, ip, False, "الحساب موقوف")
            raise HTTPException(status_code=403, detail="تم إيقاف هذا الحساب من قبل الإدارة")

        ok_dev, dev_err = _register_or_check_device(conn, row["id"], row["role"], req.device_fingerprint, req.device_name, ua, ip)
        if not ok_dev:
            _log_auth(conn, row["id"], ident, "password", req.device_fingerprint, ip, False, dev_err)
            raise HTTPException(status_code=403, detail=dev_err)

        _log_auth(conn, row["id"], ident, "password", req.device_fingerprint, ip, True, "تم الدخول بنجاح")
        token = create_access_token(row["id"], row["role"], req.device_fingerprint)
        user_info = _public_user_dict(conn, row["id"])

    response.set_cookie("amer_token", token, httponly=True, samesite="lax", max_age=60 * 60 * 24 * 7)
    return {"ok": True, "access_token": token, "user": user_info}


@router.post("/auth/logout")
def logout(response: Response):
    response.delete_cookie("amer_token")
    return {"ok": True}


@router.get("/auth/me")
def auth_me(user: dict = Depends(get_current_user)):
    return {"ok": True, "user": user}


@router.post("/auth/register-student")
def register_student(req: RegisterStudentRequest, request: Request):
    with db_session() as conn:
        if conn.execute("SELECT 1 FROM users WHERE username = ?", (req.username.strip(),)).fetchone():
            raise HTTPException(status_code=400, detail="اسم المستخدم مستخدم مسبقاً")
        gid = req.grade_id
        st_id = None
        if not gid:
            g_row = conn.execute("SELECT id, stage_id FROM grades WHERE name = 'الرابع العلمي' LIMIT 1").fetchone()
            if g_row:
                gid, st_id = g_row["id"], g_row["stage_id"]
        else:
            g_row = conn.execute("SELECT stage_id FROM grades WHERE id = ?", (gid,)).fetchone()
            st_id = g_row["stage_id"] if g_row else None

        sec_id = req.section_id
        if not sec_id and gid:
            s_row = conn.execute("SELECT id FROM sections WHERE grade_id = ? LIMIT 1", (gid,)).fetchone()
            sec_id = s_row["id"] if s_row else None

        cur = conn.execute(
            "INSERT INTO users (username, full_name, phone, email, password_hash, pin_hash, role, is_active) VALUES (?, ?, ?, ?, ?, ?, 'student', 1)",
            (req.username.strip(), req.full_name.strip(), req.phone, req.email, hash_secret(req.password), hash_secret(req.pin or "123456")),
        )
        uid = cur.lastrowid
        code = f"AMR-2027-{uid:03d}"
        qr_tok = generate_qr_token()
        conn.execute(
            """
            INSERT INTO student_profiles (user_id, student_code, academic_year, stage_id, grade_id, section_id, qr_token, qr_version, qr_activated, max_devices, points)
            VALUES (?, ?, ?, ?, ?, ?, ?, 1, 0, 3, 0)
            """,
            (uid, code, req.academic_year or DEFAULT_ACADEMIC_YEAR, st_id, gid, sec_id, qr_tok),
        )
        user_info = _public_user_dict(conn, uid)
    return {"ok": True, "user": user_info, "qr_payload": f"AMERQR|v1|{qr_tok}"}


# ---- Users Administration (General Director & Supervisor) ----
@router.get("/users")
def list_users(
    role: str | None = Query(default=None),
    grade_id: int | None = Query(default=None),
    q: str | None = Query(default=None),
    user: dict = Depends(require_roles("general_director", "admin_supervisor", "teacher")),
):
    where = ["1=1"]
    params: list[Any] = []
    if role:
        where.append("u.role = ?")
        params.append(role)
    if user["role"] == "teacher" and not role:
        where.append("u.role = 'student'")
    if grade_id:
        where.append("sp.grade_id = ?")
        params.append(grade_id)
    if q:
        where.append("(u.full_name LIKE ? OR u.username LIKE ? OR sp.student_code LIKE ?)")
        like = f"%{q.strip()}%"
        params.extend([like, like, like])

    with db_session() as conn:
        rows = dicts_from_rows(
            conn.execute(
                f"""
                SELECT u.id, u.username, u.full_name, u.phone, u.email, u.role, u.is_active, u.created_at,
                       sp.student_code, sp.grade_id, sp.stage_id, sp.section_id, sp.academic_year,
                       sp.qr_token, sp.qr_version, sp.qr_activated, sp.points, sp.max_devices,
                       g.name AS grade_name, st.name AS stage_name, sec.name AS section_name,
                       tp.specialization
                FROM users u
                LEFT JOIN student_profiles sp ON sp.user_id = u.id
                LEFT JOIN grades g ON g.id = sp.grade_id
                LEFT JOIN stages st ON st.id = sp.stage_id
                LEFT JOIN sections sec ON sec.id = sp.section_id
                LEFT JOIN teacher_profiles tp ON tp.user_id = u.id
                WHERE {' AND '.join(where)}
                ORDER BY u.id DESC
                """,
                params,
            ).fetchall()
        )
    return {"ok": True, "users": rows}


@router.post("/users")
def create_user(req: CreateUserRequest, actor: dict = Depends(require_roles("general_director", "admin_supervisor"))):
    valid_roles = ("general_director", "admin_supervisor", "teacher", "student", "parent")
    if req.role not in valid_roles:
        raise HTTPException(status_code=400, detail="نوع الحساب غير صحيح")
    if req.role == "general_director" and actor["role"] != "general_director":
        raise HTTPException(status_code=403, detail="المدير العام فقط يمكنه إنشاء حساب مدير عام")

    with db_session() as conn:
        if conn.execute("SELECT 1 FROM users WHERE username = ?", (req.username.strip(),)).fetchone():
            raise HTTPException(status_code=400, detail="اسم المستخدم موجود مسبقاً")
        cur = conn.execute(
            "INSERT INTO users (username, full_name, phone, email, password_hash, pin_hash, role, is_active) VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
            (req.username.strip(), req.full_name.strip(), req.phone, req.email, hash_secret(req.password), hash_secret(req.pin or "123456"), req.role),
        )
        uid = cur.lastrowid
        if req.role == "student":
            gid = req.grade_id
            st_id = None
            if gid:
                gr = conn.execute("SELECT stage_id FROM grades WHERE id = ?", (gid,)).fetchone()
                st_id = gr["stage_id"] if gr else None
            else:
                gr = conn.execute("SELECT id, stage_id FROM grades WHERE name = 'الرابع العلمي' LIMIT 1").fetchone()
                if gr:
                    gid, st_id = gr["id"], gr["stage_id"]
            sec_id = req.section_id
            if not sec_id and gid:
                sr = conn.execute("SELECT id FROM sections WHERE grade_id = ? LIMIT 1", (gid,)).fetchone()
                sec_id = sr["id"] if sr else None
            qr_tok = generate_qr_token()
            conn.execute(
                """
                INSERT INTO student_profiles (user_id, student_code, academic_year, stage_id, grade_id, section_id, qr_token, qr_version, qr_activated, max_devices, points)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1, 0, 3, 0)
                """,
                (uid, f"AMR-2027-{uid:03d}", req.academic_year or DEFAULT_ACADEMIC_YEAR, st_id, gid, sec_id, qr_tok),
            )
        elif req.role == "teacher":
            conn.execute(
                "INSERT INTO teacher_profiles (user_id, specialization, bio, phone_public) VALUES (?, ?, ?, ?)",
                (uid, req.specialization or "اللغة العربية", req.bio, req.phone),
            )
        info = _public_user_dict(conn, uid)
    return {"ok": True, "user": info}


@router.put("/users/{user_id}")
def update_user(user_id: int, req: UpdateUserRequest, actor: dict = Depends(require_roles("general_director", "admin_supervisor"))):
    with db_session() as conn:
        target = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not target:
            raise HTTPException(status_code=404, detail="المستخدم غير موجود")
        if target["role"] == "general_director" and actor["role"] != "general_director":
            raise HTTPException(status_code=403, detail="لا يمكن تعديل حساب المدير العام")

        if req.full_name is not None:
            conn.execute("UPDATE users SET full_name = ? WHERE id = ?", (req.full_name.strip(), user_id))
        if req.phone is not None:
            conn.execute("UPDATE users SET phone = ? WHERE id = ?", (req.phone, user_id))
        if req.email is not None:
            conn.execute("UPDATE users SET email = ? WHERE id = ?", (req.email, user_id))
        if req.is_active is not None:
            conn.execute("UPDATE users SET is_active = ? WHERE id = ?", (1 if req.is_active else 0, user_id))
        if req.password:
            conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_secret(req.password), user_id))
        if req.pin:
            conn.execute("UPDATE users SET pin_hash = ? WHERE id = ?", (hash_secret(req.pin), user_id))
        if req.grade_id is not None and target["role"] == "student":
            gr = conn.execute("SELECT stage_id FROM grades WHERE id = ?", (req.grade_id,)).fetchone()
            conn.execute("UPDATE student_profiles SET grade_id = ?, stage_id = ? WHERE user_id = ?", (req.grade_id, gr["stage_id"] if gr else None, user_id))
        if req.section_id is not None and target["role"] == "student":
            conn.execute("UPDATE student_profiles SET section_id = ? WHERE user_id = ?", (req.section_id, user_id))
        if req.specialization is not None and target["role"] == "teacher":
            conn.execute("UPDATE teacher_profiles SET specialization = ? WHERE user_id = ?", (req.specialization, user_id))
        info = _public_user_dict(conn, user_id)
    return {"ok": True, "user": info}


# ---- Secure QR Barcode System (Section 5) ----
@router.get("/qr/card/{student_id}")
def get_qr_card(student_id: int, actor: dict = Depends(get_current_user)):
    if actor["role"] == "student" and actor["id"] != student_id:
        raise HTTPException(status_code=403, detail="لا يمكنك عرض بطاقة طالب آخر")
    with db_session() as conn:
        if actor["role"] == "parent":
            lk = conn.execute("SELECT 1 FROM parent_student_links WHERE parent_id = ? AND student_id = ?", (actor["id"], student_id)).fetchone()
            if not lk:
                raise HTTPException(status_code=403, detail="هذا الطالب غير مرتبط بحسابك")
        card = _public_user_dict(conn, student_id)
        if not card or card["role"] != "student":
            raise HTTPException(status_code=404, detail="بيانات الطالب غير موجودة")
    qr_payload = f"AMERQR|v{card['qr_version']}|{card['qr_token']}"
    return {
        "ok": True,
        "platform_name": PLATFORM_NAME,
        "student": card,
        "qr_payload": qr_payload,
        "qr_image_url": f"/api/qr/image/{student_id}",
        "security_notice": "يمثل الباركود وسيلة للوصول الآمن فقط ويجب إدخال كلمة المرور أو رمز التحقق (PIN) لإتمام تسجيل الدخول.",
    }


@router.get("/qr/image/{student_id}")
def get_qr_image(student_id: int):
    with db_session() as conn:
        sp = conn.execute("SELECT qr_token, qr_version FROM student_profiles WHERE user_id = ?", (student_id,)).fetchone()
        if not sp:
            raise HTTPException(status_code=404, detail="بطاقة الطالب غير موجودة")
    payload = f"AMERQR|v{sp['qr_version']}|{sp['qr_token']}"
    img = qrcode.make(payload)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return StreamingResponse(buf, media_type="image/png", headers={"Cache-Control": "no-store"})


@router.post("/qr/scan-image")
async def scan_qr_image(file: UploadFile = File(...)):
    """Decode uploaded QR image using zbarimg and return masked student card preview requiring PIN/password."""
    raw_bytes = await file.read()
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        tf.write(raw_bytes)
        tmp_path = Path(tf.name)
    try:
        proc = subprocess.run(["zbarimg", "--raw", "-q", str(tmp_path)], capture_output=True, text=True, timeout=10)
        decoded = (proc.stdout or "").strip().splitlines()
        payload = decoded[0].strip() if decoded else ""
    finally:
        tmp_path.unlink(missing_ok=True)

    if not payload:
        raise HTTPException(status_code=400, detail="تعذر قراءة رمز QR واضح من الصورة. يرجى المحاولة بصورة أوضح.")

    tok, ver = _parse_qr_payload(payload)
    with db_session() as conn:
        sp = conn.execute(
            """
            SELECT u.id, u.full_name, u.is_active, sp.student_code, sp.qr_version, sp.qr_activated, g.name AS grade_name
            FROM student_profiles sp
            JOIN users u ON u.id = sp.user_id
            LEFT JOIN grades g ON g.id = sp.grade_id
            WHERE sp.qr_token = ?
            """,
            (tok,),
        ).fetchone()
        if not sp:
            raise HTTPException(status_code=404, detail="رمز QR غير صالح أو تم إلغاؤه وإصدار بديل.")
        if ver is not None and ver != sp["qr_version"]:
            raise HTTPException(status_code=403, detail="تم إلغاء هذه النسخة من الباركود وإصدار باركود جديد بديل.")
        if not sp["is_active"]:
            raise HTTPException(status_code=403, detail="حساب الطالب موقوف حالياً.")

    parts = sp["full_name"].split()
    masked_name = f"{parts[0]} {parts[-1][0]}***" if len(parts) > 1 else sp["full_name"]
    return {
        "ok": True,
        "qr_payload": payload,
        "student_code": sp["student_code"],
        "masked_name": masked_name,
        "grade_name": sp["grade_name"] or "",
        "requires_secret": True,
        "message": "تم التعرف على البطاقة. يرجى إدخال رمز التحقق (PIN) أو كلمة المرور لتأكيد هويتك.",
    }


@router.post("/qr/login")
def qr_login(req: QRLoginRequest, request: Request, response: Response):
    ip = request.client.host if request.client else ""
    ua = request.headers.get("User-Agent", "")
    tok, ver = _parse_qr_payload(req.qr_payload)

    if not req.secret or not req.secret.strip():
        raise HTTPException(status_code=400, detail="يجب إدخال كلمة المرور أو رمز التحقق (PIN)؛ الباركود وحده لا يكفي لتسجيل الدخول.")

    with db_session() as conn:
        row = conn.execute(
            """
            SELECT u.*, sp.qr_token, sp.qr_version, sp.qr_activated, sp.student_code
            FROM student_profiles sp
            JOIN users u ON u.id = sp.user_id
            WHERE sp.qr_token = ?
            """,
            (tok,),
        ).fetchone()
        if not row:
            _log_auth(conn, None, tok, "qr", req.device_fingerprint, ip, False, "باركود غير معروف أو ملغى")
            raise HTTPException(status_code=401, detail="رمز QR غير صالح أو تم إلغاؤه")
        if ver is not None and ver != row["qr_version"]:
            _log_auth(conn, row["id"], row["username"], "qr", req.device_fingerprint, ip, False, "نسخة باركود ملغاة")
            raise HTTPException(status_code=403, detail="هذا الباركود ملغى وتم إصدار بديل عنه")
        if not row["is_active"]:
            _log_auth(conn, row["id"], row["username"], "qr", req.device_fingerprint, ip, False, "الحساب موقوف")
            raise HTTPException(status_code=403, detail="الحساب موقوف من قبل الإدارة")

        secret_ok = verify_secret(req.secret.strip(), row["pin_hash"]) or verify_secret(req.secret.strip(), row["password_hash"])
        if not secret_ok:
            _log_auth(conn, row["id"], row["username"], "qr", req.device_fingerprint, ip, False, "رمز التحقق أو كلمة المرور خاطئة")
            raise HTTPException(status_code=401, detail="رمز التحقق (PIN) أو كلمة المرور غير صحيحة")

        ok_dev, dev_err = _register_or_check_device(conn, row["id"], row["role"], req.device_fingerprint, req.device_name, ua, ip)
        if not ok_dev:
            _log_auth(conn, row["id"], row["username"], "qr", req.device_fingerprint, ip, False, dev_err)
            raise HTTPException(status_code=403, detail=dev_err)

        # Activate card upon first verified login
        if not row["qr_activated"]:
            conn.execute("UPDATE student_profiles SET qr_activated = 1 WHERE user_id = ?", (row["id"],))
        _log_auth(conn, row["id"], row["username"], "qr", req.device_fingerprint, ip, True, "تم الدخول الآمن بالباركود + رمز التحقق")
        token = create_access_token(row["id"], row["role"], req.device_fingerprint)
        user_info = _public_user_dict(conn, row["id"])

    response.set_cookie("amer_token", token, httponly=True, samesite="lax", max_age=60 * 60 * 24 * 7)
    return {"ok": True, "access_token": token, "user": user_info}


@router.post("/qr/regenerate/{student_id}")
def regenerate_qr(student_id: int, actor: dict = Depends(require_roles("general_director", "admin_supervisor"))):
    with db_session() as conn:
        sp = conn.execute("SELECT qr_version FROM student_profiles WHERE user_id = ?", (student_id,)).fetchone()
        if not sp:
            raise HTTPException(status_code=404, detail="الطالب غير موجود")
        new_ver = int(sp["qr_version"]) + 1
        new_tok = generate_qr_token()
        conn.execute(
            "UPDATE student_profiles SET qr_token = ?, qr_version = ?, qr_activated = 0 WHERE user_id = ?",
            (new_tok, new_ver, student_id),
        )
    return {
        "ok": True,
        "qr_version": new_ver,
        "qr_token": new_tok,
        "qr_payload": f"AMERQR|v{new_ver}|{new_tok}",
        "message": "تم إلغاء الباركود السابق وإصدار باركود بديل جديد.",
    }


# ---- Devices & Auth Audit Logs ----
@router.get("/devices")
def list_devices(user_id: int | None = Query(default=None), actor: dict = Depends(get_current_user)):
    target_uid = actor["id"]
    if user_id and actor["role"] in ("general_director", "admin_supervisor"):
        target_uid = user_id
    with db_session() as conn:
        if actor["role"] in ("general_director", "admin_supervisor") and user_id is None:
            rows = dicts_from_rows(
                conn.execute(
                    """
                    SELECT d.*, u.full_name, u.username, u.role
                    FROM user_devices d JOIN users u ON u.id = d.user_id
                    ORDER BY d.last_seen_at DESC LIMIT 200
                    """
                ).fetchall()
            )
        else:
            rows = dicts_from_rows(
                conn.execute("SELECT * FROM user_devices WHERE user_id = ? ORDER BY last_seen_at DESC", (target_uid,)).fetchall()
            )
    return {"ok": True, "devices": rows}


@router.delete("/devices/{device_id}")
def revoke_device(device_id: int, actor: dict = Depends(get_current_user)):
    with db_session() as conn:
        dev = conn.execute("SELECT * FROM user_devices WHERE id = ?", (device_id,)).fetchone()
        if not dev:
            raise HTTPException(status_code=404, detail="الجهاز غير موجود")
        if dev["user_id"] != actor["id"] and actor["role"] not in ("general_director", "admin_supervisor"):
            raise HTTPException(status_code=403, detail="غير مصرح لك بإدارة هذا الجهاز")
        conn.execute("UPDATE user_devices SET is_authorized = 0 WHERE id = ?", (device_id,))
    return {"ok": True, "message": "تم إلغاء تصريح الجهاز بنجاح."}


@router.get("/auth/logs")
def get_auth_logs(actor: dict = Depends(require_roles("general_director", "admin_supervisor"))):
    with db_session() as conn:
        rows = dicts_from_rows(
            conn.execute(
                """
                SELECT l.*, u.full_name, u.role
                FROM auth_logs l LEFT JOIN users u ON u.id = l.user_id
                ORDER BY l.id DESC LIMIT 200
                """
            ).fetchall()
        )
    return {"ok": True, "logs": rows}
