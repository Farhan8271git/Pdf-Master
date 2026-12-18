import logging
import shutil

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from app.services.page_number_service import (
    PageNumberValidationError,
    add_page_numbers,
)
from app.utils.pdf_validation import PDFValidationError


logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/page-numbers")
async def page_number_controller(
    file: UploadFile = File(...)
):
    try:
        output_path, work_dir = await add_page_numbers(file)

        return FileResponse(
            path=output_path,
            media_type="application/pdf",
            filename="numbered.pdf",
            background=BackgroundTask(
                shutil.rmtree,
                work_dir,
                ignore_errors=True
            )
        )

    except (PageNumberValidationError, PDFValidationError) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    except Exception:
        logger.exception("Unexpected error during PDF page numbering")

        raise HTTPException(
            status_code=500,
            detail="Failed to add page numbers to PDF."
        )