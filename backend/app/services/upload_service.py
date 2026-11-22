import uuid
from pathlib import Path

from fastapi import UploadFile

BASE_DIR = Path(__file__).resolve().parents[2]
UPLOAD_DIR = BASE_DIR / "storage" / "uploads"

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
CHUNK_SIZE = 1024 * 1024  # 1 MB


class UploadValidationError(Exception):
    """Raised when an uploaded PDF fails validation."""


async def save_pdf(upload: UploadFile) -> dict:
    if not upload.filename:
        raise UploadValidationError("Filename is required.")

    if Path(upload.filename).suffix.lower() != ".pdf":
        raise UploadValidationError("Only PDF files are allowed.")

    file_id = str(uuid.uuid4())
    filename = f"{file_id}.pdf"

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    file_path = UPLOAD_DIR / filename
    temp_path = UPLOAD_DIR / f"{file_id}.part"

    file_size = 0

    try:
        header = await upload.read(8)

        if not header.startswith(b"%PDF-"):
            raise UploadValidationError("Invalid PDF file signature.")

        with temp_path.open("xb") as output_file:
            output_file.write(header)
            file_size += len(header)

            while True:
                chunk = await upload.read(CHUNK_SIZE)

                if not chunk:
                    break

                file_size += len(chunk)

                if file_size > MAX_FILE_SIZE:
                    raise UploadValidationError(
                        "PDF exceeds the maximum allowed size of 10 MB."
                    )

                output_file.write(chunk)

        temp_path.replace(file_path)

        return {
            "success": True,
            "message": "PDF uploaded successfully.",
            "file_id": file_id,
            "filename": filename,
            "file_size": file_size,
            "content_type": "application/pdf"
        }

    except Exception:
        if temp_path.exists():
            temp_path.unlink()
        raise

    finally:
        await upload.close()