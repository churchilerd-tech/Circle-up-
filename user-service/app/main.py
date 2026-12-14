from fastapi import FastAPI
from sqlalchemy import text
from database import engine

app = FastAPI(
    title="CircleUp User Service",
    description="User management API for CircleUp",
    version="1.0.0"
)

@app.get("/")
def home():
    return {
        "message": "Welcome to CircleUp User Service!"
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
@app.get("/db-test")
def test_database():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "success",
            "message": "PostgreSQL connected successfully!"
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }