import shutil
import tempfile
from pathlib import Path

from fastapi import UploadFile
from pypdf import PdfWriter

from app.config import MAX_FILE_SIZE, PROCESSED_DIR
from app.utils.pdf_validation import PDFValidationError, validate_pdf


class CompressValidationError(Exception):
   "Raised when a PDF cannot be compressed due to invalid input."


async def compress_pdf(file: UploadFile) -> tuple[Path, Path]:
    "Compress a PDF and return the output path and temporary directory."

    work_dir = None

    try:
        # Validate the uploaded filename.
        filename = Path(file.filename or "").name

        if not filename or Path(filename).suffix.lower() != ".pdf":
            raise CompressValidationError(
                "Only PDF files are allowed."
            )

        # Create a temporary working directory.
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

        work_dir = Path(
            tempfile.mkdtemp(
                prefix="compress_",
                dir=PROCESSED_DIR
            )
        )

        input_path = work_dir / "original.pdf"
        output_path = work_dir / "compressed.pdf"

        # Save the uploaded file with a size limit.
        total_size = 0

        with input_path.open("wb") as destination:
            while chunk := await file.read(1024 * 1024):
                total_size += len(chunk)

                if total_size > MAX_FILE_SIZE:
                    raise CompressValidationError(
                        "PDF file exceeds the 10 MB size limit."
                    )

                destination.write(chunk)

        if total_size == 0:
            raise CompressValidationError(
                "Uploaded PDF file is empty."
            )

        # Verify the PDF file signature.
        with input_path.open("rb") as source:
            if not source.read(5).startswith(b"%PDF-"):
                raise CompressValidationError(
                    "Uploaded file is not a valid PDF."
                )

        # Validate PDF structure.
        validate_pdf(input_path)

        # Compress PDF content streams.
        writer = PdfWriter()

        try:
            writer.append(str(input_path))

            for page in writer.pages:
                page.compress_content_streams()

            with output_path.open("wb") as destination:
                writer.write(destination)

        finally:
            writer.close()

        # Validate the generated PDF.
        validate_pdf(output_path)

        return output_path, work_dir

    except (CompressValidationError, PDFValidationError):
        if work_dir:
            shutil.rmtree(work_dir, ignore_errors=True)
        raise

    except Exception:
        if work_dir:
            shutil.rmtree(work_dir, ignore_errors=True)
        raise

    finally:
        await file.close()