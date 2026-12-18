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


class WatermarkValidationError(Exception):
    """Raised when watermark input is invalid."""


async def watermark_pdf(
    file: UploadFile,
    text: str
) -> tuple[Path, Path]:
    """Apply a diagonal watermark to every page of a PDF."""

    work_dir = None

    try:
        # Validate filename.
        filename = Path(file.filename or "").name

        if not filename or Path(filename).suffix.lower() != ".pdf":
            raise WatermarkValidationError(
                "Only PDF files are allowed."
            )

        # Validate watermark text.
        text = text.strip()

        if not text:
            raise WatermarkValidationError(
                "Watermark text is required."
            )

        if len(text) > 100:
            raise WatermarkValidationError(
                "Watermark text cannot exceed 100 characters."
            )

        # Create temporary working directory.
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

        work_dir = Path(
            tempfile.mkdtemp(
                prefix="watermark_",
                dir=PROCESSED_DIR
            )
        )

        input_path = work_dir / "original.pdf"
        output_path = work_dir / "watermarked.pdf"

        # Save uploaded PDF with a size limit.
        total_size = 0

        with input_path.open("wb") as destination:
            while chunk := await file.read(1024 * 1024):
                total_size += len(chunk)

                if total_size > MAX_FILE_SIZE:
                    raise WatermarkValidationError(
                        "PDF file exceeds the 10 MB size limit."
                    )

                destination.write(chunk)

        if total_size == 0:
            raise WatermarkValidationError(
                "Uploaded PDF file is empty."
            )

        # Verify PDF signature.
        with input_path.open("rb") as source:
            if source.read(5) != b"%PDF-":
                raise WatermarkValidationError(
                    "Uploaded file is not a valid PDF."
                )

        # Validate PDF structure.
        page_count = validate_pdf(input_path)

        reader = PdfReader(str(input_path), strict=True)
        writer = PdfWriter(clone_from=reader)

        try:
            for  page in writer.pages:
                # Generate watermark overlay for current page size.
                page_width = float(page.mediabox.width)
                page_height = float(page.mediabox.height)

                overlay_buffer = BytesIO()

                watermark_canvas = canvas.Canvas(
                    overlay_buffer,
                    pagesize=(page_width, page_height)
                )

                watermark_canvas.saveState()

                watermark_canvas.setFillColor(
                    Color(0.5, 0.5, 0.5, alpha=0.25)
                )

                watermark_canvas.setFont(
                    "Helvetica-Bold",
                    45
                )

                watermark_canvas.translate(
                    page_width / 2,
                    page_height / 2
                )

                watermark_canvas.rotate(45)

                watermark_canvas.drawCentredString(
                    0,
                    0,
                    text
                )

                watermark_canvas.restoreState()
                watermark_canvas.save()

                overlay_buffer.seek(0)

                overlay_reader = PdfReader(overlay_buffer)
                overlay_page = overlay_reader.pages[0]

                page.merge_page(overlay_page)

                overlay_reader.close()
                overlay_buffer.close()

            # Write watermarked PDF.
            with output_path.open("wb") as destination:
                writer.write(destination)

        finally:
            writer.close()
            reader.close()

        # Verify generated PDF.
        output_page_count = validate_pdf(output_path)

        if output_page_count != page_count:
            raise WatermarkValidationError(
                "Watermark processing changed the PDF page count."
            )

        return output_path, work_dir

    except (WatermarkValidationError, PDFValidationError):
        if work_dir:
            shutil.rmtree(work_dir, ignore_errors=True)
        raise

    except Exception:
        if work_dir:
            shutil.rmtree(work_dir, ignore_errors=True)
        raise

    finally:
        await file.close()