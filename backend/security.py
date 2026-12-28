"""Security utilities: PBKDF2 hashing, signed tokens, Fernet secret vault, and RBAC dependencies."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Callable

from cryptography.fernet import Fernet
from fastapi import Depends, HTTPException, Query, Request, status

from backend.config import MASTER_KEY_PATH, TOKEN_EXPIRY_SECONDS, TOKEN_SECRET_PATH
from backend.database import db_session, dict_from_row


def _load_or_create_secret(path, generator: Callable[[], bytes]) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.stat().st_size > 0:
        return path.read_bytes().strip()
    data = generator()
    path.write_bytes(data)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return data


def get_fernet() -> Fernet:
    key = _load_or_create_secret(MASTER_KEY_PATH, Fernet.generate_key)
    return Fernet(key)


def encrypt_secret(plain_text: str) -> str:
    if not plain_text:
        return ""
    return get_fernet().encrypt(plain_text.encode("utf-8")).decode("utf-8")


def decrypt_secret(cipher_text: str) -> str:
    if not cipher_text:
        return ""
    try:
        return get_fernet().decrypt(cipher_text.encode("utf-8")).decode("utf-8")
    except Exception:
        return ""


def _token_secret() -> bytes:
    return _load_or_create_secret(TOKEN_SECRET_PATH, lambda: secrets.token_hex(32).encode("utf-8"))


def hash_secret(plain: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", plain.encode("utf-8"), bytes.fromhex(salt), 200_000)
    return f"pbkdf2_sha256$200000${salt}${dk.hex()}"


def verify_secret(plain: str, stored_hash: str) -> bool:
    if not plain or not stored_hash:
        return False
    try:
        algo, iters_s, salt_hex, expected_hex = stored_hash.split("$")
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac(
            "sha256",
            plain.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iters_s),
        )
        return hmac.compare_digest(dk.hex(), expected_hex)
    except Exception:
        return False


def create_access_token(user_id: int, role: str, device_fp: str = "") -> str:
    payload = {
        "uid": user_id,
        "role": role,
        "dfp": device_fp,
        "exp": int(time.time()) + TOKEN_EXPIRY_SECONDS,
        "iat": int(time.time()),
    }
    raw = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8")).rstrip(b"=")
    sig = hmac.new(_token_secret(), raw, hashlib.sha256).digest()
    sig_b64 = base64.urlsafe_b64encode(sig).rstrip(b"=")
    return f"{raw.decode('ascii')}.{sig_b64.decode('ascii')}"


def decode_access_token(token: str) -> dict | None:
    if not token or "." not in token:
        return None
    try:
        raw_b64, sig_b64 = token.split(".", 1)
        expected = hmac.new(_token_secret(), raw_b64.encode("ascii"), hashlib.sha256).digest()
        expected_b64 = base64.urlsafe_b64encode(expected).rstrip(b"=").decode("ascii")
        if not hmac.compare_digest(sig_b64, expected_b64):
            return None
        padded = raw_b64 + "=" * (-len(raw_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


def _extract_token(request: Request, token_query: str | None = None) -> str | None:
    auth = request.headers.get("Authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    cookie_tok = request.cookies.get("amer_token")
    if cookie_tok:
        return cookie_tok.strip()
    if token_query:
        return token_query.strip()
    return None


def get_optional_user(
    request: Request,
    token: str | None = Query(default=None, alias="token"),
) -> dict | None:
    tok = _extract_token(request, token)
    if not tok:
        return None
    payload = decode_access_token(tok)
    if not payload:
        return None
    with db_session() as conn:
        user = dict_from_row(
            conn.execute(
                """
                SELECT u.id, u.username, u.full_name, u.phone, u.email, u.role, u.is_active, u.avatar_url, u.created_at,
                       sp.student_code, sp.stage_id, sp.grade_id, sp.section_id, sp.academic_year,
                       sp.qr_token, sp.qr_version, sp.qr_activated, sp.points,
                       g.name AS grade_name, st.name AS stage_name, sec.name AS section_name,
                       tp.specialization
                FROM users u
                LEFT JOIN student_profiles sp ON sp.user_id = u.id
                LEFT JOIN grades g ON g.id = sp.grade_id
                LEFT JOIN stages st ON st.id = sp.stage_id
                LEFT JOIN sections sec ON sec.id = sp.section_id
                LEFT JOIN teacher_profiles tp ON tp.user_id = u.id
                WHERE u.id = ?
                """,
                (payload["uid"],),
            ).fetchone()
        )
        if not user or not user["is_active"]:
            return None
        dfp = payload.get("dfp") or ""
        if dfp:
            dev = conn.execute(
                "SELECT is_authorized FROM user_devices WHERE user_id = ? AND device_fingerprint = ?",
                (user["id"], dfp),
            ).fetchone()
            if dev and dev["is_authorized"] == 0:
                return None
        user["device_fingerprint"] = dfp
        return user


def get_current_user(user: dict | None = Depends(get_optional_user)) -> dict:
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="يرجى تسجيل الدخول للمتابعة",
        )
    return user


def require_roles(*roles: str) -> Callable:
    def _checker(user: dict = Depends(get_current_user)) -> dict:
        if user["role"] not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="لا تملك الصلاحية الكافية لتنفيذ هذا الإجراء",
            )
        return user

    return _checker


def can_access_student_data(actor: dict, student_id: int) -> bool:
    if actor["role"] in ("general_director", "admin_supervisor", "teacher"):
        return True
    if actor["role"] == "student":
        return int(actor["id"]) == int(student_id)
    if actor["role"] == "parent":
        with db_session() as conn:
            row = conn.execute(
                "SELECT 1 FROM parent_student_links WHERE parent_id = ? AND student_id = ?",
                (actor["id"], student_id),
            ).fetchone()
            return row is not None
    return False


def generate_qr_token() -> str:
    return "AMR-" + secrets.token_urlsafe(12).replace("_", "X").replace("-", "Y")[:16].upper()


def generate_verify_code() -> str:
    return "CERT-" + secrets.token_hex(4).upper()


def mask_secret(val: str) -> str:
    if not val:
        return ""
    if len(val) <= 8:
        return "••••••••"
    return f"{val[:4]}••••{val[-4:]}"
