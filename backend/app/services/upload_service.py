
import uuid
from pathlib import Path

from fastapi import UploadFile
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.config import (
    CHUNK_SIZE,
    MAX_FILE_SIZE,
    UPLOAD_DIR,
)


class UploadValidationError(Exception):
    """Raised when an uploaded PDF fails validation."""


def validate_pdf(file_path: Path) -> None:
    """Validate the structural integrity of a PDF file."""

    try:
        reader = PdfReader(str(file_path), strict=True)

        if reader.is_encrypted:
            raise UploadValidationError(
                "Encrypted PDFs are not supported."
            )

        if len(reader.pages) == 0:
            raise UploadValidationError(
                "PDF must contain at least one page."
            )

    except UploadValidationError:
        raise

    except Exception as error:
        raise UploadValidationError(
            "The uploaded file is corrupted or is not a valid PDF."
        ) from error


async def save_pdf(upload: UploadFile) -> dict:
    """Validate and save an uploaded PDF."""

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
            raise UploadValidationError(
                "Invalid PDF file signature."
            )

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

        validate_pdf(temp_path)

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
