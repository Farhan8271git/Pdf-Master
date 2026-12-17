import logging
import shutil

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from app.services.unlock_service import (
    UnlockValidationError,
    unlock_pdf,
)
from app.utils.pdf_validation import PDFValidationError


logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/unlock")
async def unlock_pdf_controller(
    file: UploadFile = File(...),
    password: str = Form(...)
):
    try:
        output_path, work_dir = await unlock_pdf(
            file=file,
            password=password
        )

        return FileResponse(
            path=output_path,
            media_type="application/pdf",
            filename="unlocked.pdf",
            background=BackgroundTask(
                shutil.rmtree,
                work_dir,
                ignore_errors=True
            )
        )

    except (UnlockValidationError, PDFValidationError) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    except Exception as error:
        logger.exception("Unexpected error during PDF unlocking")

        raise HTTPException(
            status_code=500,
            detail="Failed to unlock PDF."
        ) from error