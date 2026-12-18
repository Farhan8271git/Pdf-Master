import logging
import shutil

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from app.services.watermark_service import (
    WatermarkValidationError,
    watermark_pdf,
)
from app.utils.pdf_validation import PDFValidationError


logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/watermark")
async def watermark_pdf_controller(
    file: UploadFile = File(...),
    text: str = Form(...)
):
    try:
        output_path, work_dir = await watermark_pdf(
            file=file,
            text=text
        )

        return FileResponse(
            path=output_path,
            media_type="application/pdf",
            filename="watermarked.pdf",
            background=BackgroundTask(
                shutil.rmtree,
                work_dir,
                ignore_errors=True
            )
        )

    except (WatermarkValidationError, PDFValidationError) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    except Exception:
        logger.exception("Unexpected error during PDF watermarking")

        raise HTTPException(
            status_code=500,
            detail="Failed to watermark PDF."
        )