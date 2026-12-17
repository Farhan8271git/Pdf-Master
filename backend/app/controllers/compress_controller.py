import shutil
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from app.services.compress_service import (
    CompressValidationError,
    compress_pdf,
)
from app.utils.pdf_validation import PDFValidationError


router = APIRouter()


@router.post("/compress")
async def compress_pdf_controller(
    file: UploadFile = File(...)
):
    try:
        output_path, work_dir = await compress_pdf(file)

        return FileResponse(
            path=output_path,
            media_type="application/pdf",
            filename="compressed.pdf",
            background=BackgroundTask(
                shutil.rmtree,
                work_dir,
                ignore_errors=True
            )
        )

    except (CompressValidationError, PDFValidationError) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Failed to compress PDF."
        ) from error