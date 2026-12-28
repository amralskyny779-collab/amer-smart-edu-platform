"""Central configuration and directory paths for the platform."""
from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
STORAGE_DIR = BASE_DIR / "storage"
VIDEOS_DIR = STORAGE_DIR / "videos"
PDFS_DIR = STORAGE_DIR / "pdfs"
IMAGES_DIR = STORAGE_DIR / "images"
HOMEWORK_DIR = STORAGE_DIR / "homework"
BACKUPS_DIR = STORAGE_DIR / "backups"
RECORDINGS_DIR = STORAGE_DIR / "recordings"
FRONTEND_DIR = BASE_DIR / "frontend"

DB_PATH = DATA_DIR / "platform.db"
MASTER_KEY_PATH = DATA_DIR / ".master.key"
TOKEN_SECRET_PATH = DATA_DIR / ".token.secret"

PLATFORM_NAME = "منصة الأستاذ عامر السكيني التعليمية الذكية"
PLATFORM_SLOGAN = "العلم يصنع المستقبل"
PLATFORM_OWNER = "الأستاذ عامر السكيني"
PLATFORM_PHONE = "07816664566"
DEFAULT_ACADEMIC_YEAR = "2026-2027"
TOKEN_EXPIRY_SECONDS = int(os.environ.get("AMER_TOKEN_TTL", 60 * 60 * 24 * 7))

for directory in [
    DATA_DIR,
    STORAGE_DIR,
    VIDEOS_DIR,
    PDFS_DIR,
    IMAGES_DIR,
    HOMEWORK_DIR,
    BACKUPS_DIR,
    RECORDINGS_DIR,
]:
    directory.mkdir(parents=True, exist_ok=True)
