from fastapi import FastAPI
from app.routes.shared_location import router as location_router
from app.routes.shared_media import router as media_router


app = FastAPI(
    title="CircleUp Shared Service",
    description="Service for sharing photos, videos, and locations",
    version="1.0.0"
)
app.include_router(location_router)
app.include_router(media_router)

@app.get("/")
def home():
    return {
        "message": "CircleUp Shared Service is running",
        "features": [
            "Photo Sharing",
            "Video Sharing",
            "Location Sharing"
        ]
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "shared-service"
    }