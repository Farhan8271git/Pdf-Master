import shutil

from fastapi import HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from app.services.merge_service import (
    merge_pdfs,
    MergeValidationError,
)

from app.utils.pdf_validation import PDFValidationError


async def merge_pdf_controller(files: list[UploadFile]) -> FileResponse:
    try:
        output_path, work_dir = await merge_pdfs(files)

        return FileResponse(
            path=output_path,
            media_type="application/pdf",
            filename="merged.pdf",
            background=BackgroundTask(
                shutil.rmtree,
                work_dir,
                ignore_errors=True
            )
        )

    except (MergeValidationError, PDFValidationError) as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while merging PDFs."
        ) from error