from fastapi import FastAPI

from app.routes.upload_routes import router as upload_router
from app.routes.merge_routes import router as merge_router
from app.routes.split_routes import router as split_router
from app.routes.rotate_routes import router as rotate_router
from app.routes.compress_routes import router as compress_router
from app.routes.protect_routes import router as protect_router
from app.routes.unlock_routes import router as unlock_router
from app.routes.watermark_routes import router as watermark_router
from app.routes.page_number_routes import router as page_number_router




app = FastAPI(
    title="PDF Master API",
    description="An all-in-one PDF management platform.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)


app.include_router(upload_router)
app.include_router(merge_router)
app.include_router(split_router)
app.include_router(rotate_router)
app.include_router( compress_router, prefix="/api/v1/pdf", tags=["PDF"] )
app.include_router( protect_router, prefix="/api/v1/pdf", tags=["PDF Protection"])
app.include_router( unlock_router, prefix="/api/v1/pdf", tags=["PDF Unlocking"] )
app.include_router( watermark_router, prefix="/api/v1/pdf", tags=["PDF Watermark"] )
app.include_router( page_number_router, prefix="/api/v1/pdf",tags=["PDF Page Numbering"] )

@app.get("/", tags=["General"])
async def home():
    return {
        "success": True,
        "message": "Welcome to PDF Master API!"
    }


@app.get("/health", tags=["General"])
async def health_check():
    return {
        "success": True,
        "message": "PDF Master API is running successfully."
    }


@app.get("/api/v1/info", tags=["General"])
async def application_info():
    return {
        "success": True,
        "application": "PDF Master",
        "version": "1.0.0"
    }