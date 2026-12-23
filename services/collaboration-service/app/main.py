from fastapi import FastAPI
from sqlalchemy import text

from app.database import Base, engine

from app.models.expense import Expense
from app.models.expense_split import ExpenseSplit
from app.models.settlement import Settlement
from app.models.event import Event
from app.models.event_participant import EventParticipant

Base.metadata.create_all(bind=engine)

from app.routes.expense import router as expense_router
from app.routes.event import router as event_router
from app.routes import auth

app = FastAPI(
    title="CircleUp Collaboration Service",
    description="Manages group expenses and events",
    version="1.0.0"
)

app.include_router(expense_router)
app.include_router(event_router)
app.include_router(auth.router)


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