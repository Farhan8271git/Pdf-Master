import shutil

from fastapi import HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from app.services.rotate_service import (
    rotate_pdf,
    RotateValidationError,
)

from app.utils.pdf_validation import PDFValidationError


async def rotate_pdf_controller(
    file: UploadFile,
    angle: int
) -> FileResponse:
    try:
        output_path, work_dir = await rotate_pdf(file, angle)

        return FileResponse(
            path=output_path,
            media_type="application/pdf",
            filename="rotated.pdf",
            background=BackgroundTask(
                shutil.rmtree,
                work_dir,
                ignore_errors=True
            )
        )

    except (RotateValidationError, PDFValidationError) as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while rotating the PDF."
        ) from error