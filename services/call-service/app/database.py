import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

Base = declarative_base()

engine = None
SessionLocal = None


def get_engine():
    global engine, SessionLocal

    if engine is None:
        if not DATABASE_URL:
            raise ValueError(
                "DATABASE_URL is not configured in Call Service .env"
            )

        engine = create_engine(
            DATABASE_URL,
            pool_pre_ping=True
        )

        SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=engine
        )

    return engine


def get_db():
    get_engine()
    session = SessionLocal()

    try:
        yield session
    finally:
        session.close()