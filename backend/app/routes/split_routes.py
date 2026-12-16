from fastapi import APIRouter, File, UploadFile

from app.controllers.split_controller import split_pdf_controller


router = APIRouter(
    prefix="/api/v1/pdf",
    tags=["PDF Operations"]
)


@router.post("/split")
async def split_pdf(
    file: UploadFile = File(...)
):
    return await split_pdf_controller(file)