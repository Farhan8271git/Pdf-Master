from fastapi import HTTPException, UploadFile, status

from app.services.upload_service import save_pdf
from app.utils.pdf_validation import PDFValidationError


async def upload_pdf_controller(file: UploadFile) -> dict:
    try:
        return await save_pdf(file)

    except PDFValidationError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred during PDF upload."
        ) from error