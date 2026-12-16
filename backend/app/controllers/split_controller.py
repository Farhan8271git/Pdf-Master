import shutil

from fastapi import HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from app.services.split_service import (
    split_pdf,
    SplitValidationError,
)

from app.utils.pdf_validation import PDFValidationError


async def split_pdf_controller(file: UploadFile) -> FileResponse:
    try:
        zip_path, work_dir = await split_pdf(file)

        return FileResponse(
            path=zip_path,
            media_type="application/zip",
            filename="split_pages.zip",
            background=BackgroundTask(
                shutil.rmtree,
                work_dir,
                ignore_errors=True
            )
        )

    except (SplitValidationError, PDFValidationError) as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while splitting the PDF."
        ) from error