from pathlib import Path

from pypdf import PdfReader


class PDFValidationError(Exception):
    """Raised when a PDF file fails structural validation."""


def validate_pdf(file_path: Path) -> int:
    """Validate a PDF and return its page count."""

    try:
        reader = PdfReader(str(file_path), strict=True)

        if reader.is_encrypted:
            raise PDFValidationError(
                "Encrypted PDFs are not supported."
            )

        page_count = len(reader.pages)

        if page_count == 0:
            raise PDFValidationError(
                "PDF must contain at least one page."
            )

        return page_count

    except PDFValidationError:
        raise

    except Exception as error:
        raise PDFValidationError(
            "The uploaded file is corrupted or is not a valid PDF."
        ) from error