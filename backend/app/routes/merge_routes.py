from fastapi import APIRouter, File, UploadFile

from app.controllers.merge_controller import merge_pdf_controller


router = APIRouter(
    prefix="/api/v1/pdf",
    tags=["PDF Operations"]
)


@router.post("/merge")
async def merge_pdfs(
    files: list[UploadFile] = File(...)
):
    return await merge_pdf_controller(files)