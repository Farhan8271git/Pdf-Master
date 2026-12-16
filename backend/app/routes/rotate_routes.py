from typing import Annotated

from fastapi import APIRouter, File, Form, UploadFile

from app.controllers.rotate_controller import rotate_pdf_controller


router = APIRouter(
    prefix="/api/v1/pdf",
    tags=["PDF Operations"]
)


@router.post("/rotate")
async def rotate_pdf(
    file: Annotated[UploadFile, File(...)],
    angle: Annotated[int, Form(...)]
):
    return await rotate_pdf_controller(file, angle)
