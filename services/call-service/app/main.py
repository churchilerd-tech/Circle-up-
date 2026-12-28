from fastapi import FastAPI

from app.routes.call_routes import router as call_router


app = FastAPI(
    title="CircleUp Call Service",
    description="Manages one-to-one and group audio/video calls",
    version="1.0.0"
)


app.include_router(call_router)


@app.get("/")
def home():
    return {
        "message": "CircleUp Call Service is running",
        "features": [
            "One-to-One Audio Calls",
            "One-to-One Video Calls",
            "Group Audio Calls",
            "Group Video Calls",
            "Call Participant Management",
            "LiveKit Integration"
        ]
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "call-service"
    }