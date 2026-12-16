from fastapi import FastAPI
from sqlalchemy import text
from app.database import engine
app = FastAPI(
    title="CircleUp Collaboration Service",
    description="Manages group expenses and events",
    version="1.0.0"
)
@app.get("/")
def home():
    return {
        "message": "Welcome to CircleUp Collaboration Service!",
        "status": "Running"
    }
@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
@app.get("/db-check")
def database_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "success",
            "message": "Neon PostgreSQL connected successfully!"
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }