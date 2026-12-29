from fastapi import FastAPI

from app.routes.call_routes import router as call_router
from app.routes.webhook_routes import router as webhook_router


app = FastAPI(
    title="CircleUp Call Service",
    description="Manages one-to-one and group audio/video calls",
    version="1.0.0"
)


# Register API routers
app.include_router(call_router)
app.include_router(webhook_router)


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
            "LiveKit Integration",
            "LiveKit Webhook Processing"
        ]
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "call-service"
    }