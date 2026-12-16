import shutil
import uuid
from pathlib import Path

from fastapi import UploadFile
from pypdf import PdfWriter

from app.config import (
    CHUNK_SIZE,
    MAX_FILE_SIZE,
    PROCESSED_DIR,
    UPLOAD_DIR,
)

from app.utils.pdf_validation import (
    PDFValidationError,
    validate_pdf,
)


class MergeValidationError(Exception):
    """Raised when PDF merging validation fails."""


async def merge_pdfs(files: list[UploadFile]) -> tuple[Path, Path]:
    """Merge multiple PDF files and return the output path and work directory."""

    if len(files) < 2:
        raise MergeValidationError(
            "At least two PDF files are required."
        )

    if len(files) > 10:
        raise MergeValidationError(
            "A maximum of 10 PDF files can be merged."
        )

    work_dir = PROCESSED_DIR / str(uuid.uuid4())
    work_dir.mkdir(parents=True, exist_ok=False)

    saved_files = []

    try:
        for index, upload in enumerate(files, start=1):

            if not upload.filename:
                raise MergeValidationError(
                    "Every uploaded file must have a filename."
                )

            if Path(upload.filename).suffix.lower() != ".pdf":
                raise MergeValidationError(
                    "Only PDF files are allowed."
                )

            temp_path = work_dir / f"input_{index}.pdf.part"
            file_path = work_dir / f"input_{index}.pdf"

            file_size = 0

            header = await upload.read(8)

            if not header.startswith(b"%PDF-"):
                raise MergeValidationError(
                    f"File {index} has an invalid PDF signature."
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
                        raise MergeValidationError(
                            f"File {index} exceeds the 10 MB size limit."
                        )

                    output_file.write(chunk)

            validate_pdf(temp_path)
            temp_path.replace(file_path)

            saved_files.append(file_path)

        output_path = work_dir / "merged.pdf"

        writer = PdfWriter()

        try:
            for file_path in saved_files:
                writer.append(str(file_path))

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
        for upload in files:
            await upload.close()