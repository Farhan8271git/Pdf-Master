from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

STORAGE_DIR = BASE_DIR / "storage"

UPLOAD_DIR = STORAGE_DIR / "uploads"

PROCESSED_DIR = STORAGE_DIR / "processed"

MAX_FILE_SIZE = 10 * 1024 * 1024 # 10 MB
CHUNK_SIZE = 1024 * 1024 # 1 MB