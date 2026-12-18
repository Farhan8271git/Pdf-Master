import shutil
import tempfile
from io import BytesIO
from pathlib import Path

from fastapi import UploadFile
from pypdf import PdfReader, PdfWriter
from reportlab.lib.colors import Color
from reportlab.pdfgen import canvas

from app.config import MAX_FILE_SIZE, PROCESSED_DIR
from app.utils.pdf_validation import PDFValidationError, validate_pdf


class PageNumberValidationError(Exception):
    """Raised when page numbering input is invalid."""


async def add_page_numbers(
    file: UploadFile
) -> tuple[Path, Path]:
    """Add sequential page numbers to every page of a PDF."""

    work_dir = None

    try:
        # Validate filename.
        filename = Path(file.filename or "").name

        if not filename or Path(filename).suffix.lower() != ".pdf":
            raise PageNumberValidationError(
                "Only PDF files are allowed."
            )

        # Create temporary working directory.
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

        work_dir = Path(
            tempfile.mkdtemp(
                prefix="page_numbers_",
                dir=PROCESSED_DIR
            )
        )

        input_path = work_dir / "original.pdf"
        output_path = work_dir / "numbered.pdf"

        # Save uploaded PDF with a size limit.
        total_size = 0

        with input_path.open("wb") as destination:
            while chunk := await file.read(1024 * 1024):
                total_size += len(chunk)

                if total_size > MAX_FILE_SIZE:
                    raise PageNumberValidationError(
                        "PDF file exceeds the 10 MB size limit."
                    )

                destination.write(chunk)

        if total_size == 0:
            raise PageNumberValidationError(
                "Uploaded PDF file is empty."
            )

        # Verify PDF signature.
        with input_path.open("rb") as source:
            if source.read(5) != b"%PDF-":
                raise PageNumberValidationError(
                    "Uploaded file is not a valid PDF."
                )

        # Validate PDF structure.
        page_count = validate_pdf(input_path)

        reader = PdfReader(str(input_path), strict=True)
        writer = PdfWriter(clone_from=reader)

        try:
            for page_number, page in enumerate(writer.pages, start=1):
                page_width = float(page.mediabox.width)
                page_height = float(page.mediabox.height)

                overlay_buffer = BytesIO()

                number_canvas = canvas.Canvas(
                    overlay_buffer,
                    pagesize=(page_width, page_height)
                )

                number_canvas.saveState()

                number_canvas.setFillColor(
                    Color(0.3, 0.3, 0.3)
                )

                number_canvas.setFont(
                    "Helvetica",
                    10
                )

                number_canvas.drawCentredString(
                    page_width / 2,
                    20,
                    str(page_number)
                )

                number_canvas.restoreState()
                number_canvas.save()

                overlay_buffer.seek(0)

                overlay_reader = PdfReader(overlay_buffer)
                overlay_page = overlay_reader.pages[0]

                page.merge_page(overlay_page)

                overlay_reader.close()
                overlay_buffer.close()

            # Write numbered PDF.
            with output_path.open("wb") as destination:
                writer.write(destination)

        finally:
            writer.close()
            reader.close()

        # Verify generated PDF.
        output_page_count = validate_pdf(output_path)

        if output_page_count != page_count:
            raise PageNumberValidationError(
                "Page numbering changed the PDF page count."
            )

        return output_path, work_dir

    except (PageNumberValidationError, PDFValidationError):
        if work_dir:
            shutil.rmtree(work_dir, ignore_errors=True)
        raise

    except Exception:
        if work_dir:
            shutil.rmtree(work_dir, ignore_errors=True)
        raise

    finally:
        await file.close()