from fastapi import APIRouter, File, UploadFile, status

from app.controllers.upload_controller import upload_pdf_controller
from app.schemas.upload_schema import UploadResponse


router = APIRouter(
    prefix="/api/v1/files",
    tags=["File Management"]
)


@router.post(
    "/upload",
    response_model=UploadResponse,
    status_code=status.HTTP_201_CREATED
)
async def upload_pdf(file: UploadFile = File(...)) -> dict:
    return await upload_pdf_controller(file)