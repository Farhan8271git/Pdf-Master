import shutil
import uuid
from pathlib import Path

from fastapi import UploadFile
from pypdf import PdfWriter

from app.config import (
    CHUNK_SIZE,
    MAX_FILE_SIZE,
    PROCESSED_DIR,
)

from app.utils.pdf_validation import (
    PDFValidationError,
    validate_pdf,
)


class RotateValidationError(Exception):
    """Raised when PDF rotation validation fails."""


async def rotate_pdf(
    upload: UploadFile,
    angle: int
) -> tuple[Path, Path]:
    """Rotate all pages of a PDF and return the output path and work directory."""

    if angle not in (90, 180, 270):
        raise RotateValidationError(
            "Rotation angle must be 90, 180, or 270 degrees."
        )

    work_dir = PROCESSED_DIR / str(uuid.uuid4())
    work_dir.mkdir(parents=True, exist_ok=False)

    try:
        if not upload.filename:
            raise RotateValidationError("Filename is required.")

        if Path(upload.filename).suffix.lower() != ".pdf":
            raise RotateValidationError("Only PDF files are allowed.")

        input_temp_path = work_dir / "input.pdf.part"
        input_path = work_dir / "input.pdf"
        output_path = work_dir / "rotated.pdf"

        file_size = 0
        header = await upload.read(8)

        if not header.startswith(b"%PDF-"):
            raise RotateValidationError(
                "Invalid PDF file signature."
            )

        with input_temp_path.open("xb") as output_file:
            output_file.write(header)
            file_size += len(header)

            while True:
                chunk = await upload.read(CHUNK_SIZE)

                if not chunk:
                    break

                file_size += len(chunk)

                if file_size > MAX_FILE_SIZE:
                    raise RotateValidationError(
                        "PDF exceeds the maximum allowed size of 10 MB."
                    )

                output_file.write(chunk)

        validate_pdf(input_temp_path)
        input_temp_path.replace(input_path)

        writer = PdfWriter()

        try:
            writer.append(str(input_path))

            for page in writer.pages:
                page.rotate(angle)

            with output_path.open("wb") as output_file:
                writer.write(output_file)

        finally:
            writer.close()

        validate_pdf(output_path)

        return output_path, work_dir

    except Exception:
        shutil.rmtree(work_dir, ignore_errors=True)
        raise

    finally:
        await upload.close()