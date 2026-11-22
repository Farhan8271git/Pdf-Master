from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    """
    Defines the standard response returned
    after successfully uploading a PDF.
    """

    success: bool = Field(
        description="Indicates whether the upload was successful."
    )

    message: str = Field(
        description="Response message."
    )

    file_id: str = Field(
        description="Unique identifier assigned to the uploaded PDF."
    )

    filename: str = Field(
        description="Generated filename stored on the server."
    )

    file_size: int = Field(
        gt=0,
        description="Size of the uploaded PDF in bytes."
    )

    content_type: str = Field(
        description="MIME type of the uploaded file."
    )