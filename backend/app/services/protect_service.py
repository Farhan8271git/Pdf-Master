import secrets
import shutil
import tempfile
from pathlib import Path

from fastapi import UploadFile
from pypdf import PdfReader, PdfWriter

from app.config import MAX_FILE_SIZE, PROCESSED_DIR
from app.utils.pdf_validation import PDFValidationError, validate_pdf


class ProtectValidationError(Exception):
    """Raised when PDF protection input is invalid."""


async def protect_pdf(file: UploadFile, password: str) -> tuple[Path, Path]:
    """Encrypt a PDF using AES-256 and return its output path."""

    work_dir = None

    try:
        # Validate filename.
        filename = Path(file.filename or "").name

        if not filename or Path(filename).suffix.lower() != ".pdf":
            raise ProtectValidationError("Only PDF files are allowed.")

        # Validate password.
        if not password or len(password) < 8:
            raise ProtectValidationError("Password must contain at least 8 characters.")

        # Create temporary working directory.
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

        work_dir = Path(tempfile.mkdtemp(prefix="protect_", dir=PROCESSED_DIR))

        input_path = work_dir / "original.pdf"
        output_path = work_dir / "protected.pdf"

        # Save uploaded PDF with a size limit.
        total_size = 0

        with input_path.open("wb") as destination:
            while chunk := await file.read(1024 * 1024):
                total_size += len(chunk)

                if total_size > MAX_FILE_SIZE:
                    raise ProtectValidationError(
                        "PDF file exceeds the 10 MB size limit."
                    )

                destination.write(chunk)

        if total_size == 0:
            raise ProtectValidationError("Uploaded PDF file is empty.")

        # Verify PDF signature.
        with input_path.open("rb") as source:
            if source.read(5) != b"%PDF-":
                raise ProtectValidationError("Uploaded file is not a valid PDF.")

        # Validate PDF structure.
        validate_pdf(input_path)

        # Encrypt PDF using AES-256.
        writer = PdfWriter()

        try:
            writer.append(str(input_path))

            writer.encrypt(
                user_password=password,
                owner_password=secrets.token_urlsafe(32),
                algorithm="AES-256",
            )

            with output_path.open("wb") as destination:
                writer.write(destination)

        finally:
            writer.close()

        # Verify that the generated PDF is encrypted.
        reader = PdfReader(str(output_path), strict=True)

        if not reader.is_encrypted:
            raise ProtectValidationError("Failed to protect the PDF.")

        if not reader.decrypt(password):
            raise ProtectValidationError(
                "Generated PDF encryption verification failed."
            )

        reader.close()

        return output_path, work_dir

    except (ProtectValidationError, PDFValidationError):
        if work_dir:
            shutil.rmtree(work_dir, ignore_errors=True)
        raise

    except Exception:
        if work_dir:
            shutil.rmtree(work_dir, ignore_errors=True)
        raise

    finally:
        await file.close()
