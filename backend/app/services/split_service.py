import shutil
import uuid
import zipfile
from pathlib import Path

from fastapi import UploadFile
from pypdf import PdfReader, PdfWriter

from app.config import (
    CHUNK_SIZE,
    MAX_FILE_SIZE,
    PROCESSED_DIR,
)

from app.utils.pdf_validation import (
    PDFValidationError,
    validate_pdf,
)

class SplitValidationError(Exception):
    """Raised when PDF splitting validation fails."""


async def split_pdf(upload: UploadFile) -> tuple[Path, Path]:
    """Split a PDF into individual pages and return a ZIP archive."""

    work_dir = PROCESSED_DIR / str(uuid.uuid4())
    work_dir.mkdir(parents=True, exist_ok=False)

    try:
        if not upload.filename:
            raise SplitValidationError("Filename is required.")

        if Path(upload.filename).suffix.lower() != ".pdf":
            raise SplitValidationError("Only PDF files are allowed.")

        input_path = work_dir / "input.pdf.part"
        pdf_path = work_dir / "input.pdf"

        file_size = 0

        header = await upload.read(8)

        if not header.startswith(b"%PDF-"):
            raise SplitValidationError(
                "Invalid PDF file signature."
            )

        with input_path.open("xb") as output_file:
            output_file.write(header)
            file_size += len(header)

            while True:
                chunk = await upload.read(CHUNK_SIZE)

                if not chunk:
                    break

                file_size += len(chunk)

                if file_size > MAX_FILE_SIZE:
                    raise SplitValidationError(
                        "PDF exceeds the maximum allowed size of 10 MB."
                    )

                output_file.write(chunk)

        validate_pdf(input_path)
        input_path.replace(pdf_path)

        reader = PdfReader(str(pdf_path), strict=True)

        pages_dir = work_dir / "pages"
        pages_dir.mkdir()

        for index, page in enumerate(reader.pages, start=1):
            writer = PdfWriter()
            page_path = pages_dir / f"page_{index:03d}.pdf"

            try:
                writer.add_page(page)

                with page_path.open("wb") as output_file:
                    writer.write(output_file)

            finally:
                writer.close()

        zip_path = work_dir / "split_pages.zip"

        with zipfile.ZipFile(
            zip_path,
            mode="w",
            compression=zipfile.ZIP_DEFLATED
        ) as archive:
            for page_path in sorted(pages_dir.glob("*.pdf")):
                archive.write(
                    page_path,
                    arcname=page_path.name
                )

        return zip_path, work_dir

    except Exception:
        shutil.rmtree(work_dir, ignore_errors=True)
        raise

    finally:
        await upload.close()