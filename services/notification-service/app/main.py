from fastapi import FastAPI, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.database import engine
from app.routers.notification_router import router as notification_router


app = FastAPI(
    title="CircleUp Notification Service",
    description=(
        "Manages in-app notifications and email delivery "
        "for CircleUp microservices."
    ),
    version="1.0.0"
)


# Register Notification REST endpoints.
app.include_router(notification_router)


@app.get("/", tags=["Health"])
def root():
    return {
        "service": settings.SERVICE_NAME,
        "status": "running",
        "message": "CircleUp Notification Service is operational"
    }


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "service": settings.SERVICE_NAME,
        "status": "healthy"
    }


@app.get("/health/db", tags=["Health"])
def database_health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "service": settings.SERVICE_NAME,
            "database": "connected",
            "status": "healthy"
        }

    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed"
        ) from error
