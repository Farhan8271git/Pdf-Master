import shutil
import tempfile
from pathlib import Path

from fastapi import UploadFile
from pypdf import PdfReader, PdfWriter

from app.config import MAX_FILE_SIZE, PROCESSED_DIR
from app.utils.pdf_validation import PDFValidationError


class UnlockValidationError(Exception):
    """Raised when PDF unlock input is invalid."""


async def unlock_pdf(
    file: UploadFile,
    password: str
) -> tuple[Path, Path]:
    """Remove password protection from an encrypted PDF."""

    work_dir = None

    try:
        # Validate filename.
        filename = Path(file.filename or "").name

        if not filename or Path(filename).suffix.lower() != ".pdf":
            raise UnlockValidationError(
                "Only PDF files are allowed."
            )

        # Validate password.
        if not password:
            raise UnlockValidationError(
                "Password is required."
            )

        # Create temporary working directory.
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

        work_dir = Path(
            tempfile.mkdtemp(
                prefix="unlock_",
                dir=PROCESSED_DIR
            )
        )

        input_path = work_dir / "original.pdf"
        output_path = work_dir / "unlocked.pdf"

        # Save uploaded PDF with a size limit.
        total_size = 0

        with input_path.open("wb") as destination:
            while chunk := await file.read(1024 * 1024):
                total_size += len(chunk)

                if total_size > MAX_FILE_SIZE:
                    raise UnlockValidationError(
                        "PDF file exceeds the 10 MB size limit."
                    )

                destination.write(chunk)

        if total_size == 0:
            raise UnlockValidationError(
                "Uploaded PDF file is empty."
            )

        # Verify PDF signature.
        with input_path.open("rb") as source:
            if source.read(5) != b"%PDF-":
                raise UnlockValidationError(
                    "Uploaded file is not a valid PDF."
                )

        # Read and decrypt the PDF.
        reader = PdfReader(str(input_path), strict=True)

        if not reader.is_encrypted:
            raise UnlockValidationError(
                "This PDF is not password-protected."
            )

        try:
            decrypt_result = reader.decrypt(password)

        except Exception as error:
            raise UnlockValidationError(
                "Unable to decrypt the PDF with the supplied password."
            ) from error

        if not decrypt_result:
            raise UnlockValidationError(
                "Incorrect PDF password."
            )

        # Write an unencrypted PDF.
        writer = PdfWriter()

        try:
            writer.append(reader)

            with output_path.open("wb") as destination:
                writer.write(destination)

        finally:
            writer.close()
            reader.close()

        # Verify that the output is not encrypted.
        verification_reader = PdfReader(
            str(output_path),
            strict=True
        )

        try:
            if verification_reader.is_encrypted:
                raise UnlockValidationError(
                    "Failed to remove PDF password protection."
                )

            if len(verification_reader.pages) == 0:
                raise PDFValidationError(
                    "The unlocked PDF contains no pages."
                )

        finally:
            verification_reader.close()

        return output_path, work_dir

    except (UnlockValidationError, PDFValidationError):
        if work_dir:
            shutil.rmtree(work_dir, ignore_errors=True)
        raise

    except Exception as error:
        if work_dir:
            shutil.rmtree(work_dir, ignore_errors=True)

        raise UnlockValidationError(
            "Unable to unlock this PDF file."
        ) from error

    finally:
        await file.close()