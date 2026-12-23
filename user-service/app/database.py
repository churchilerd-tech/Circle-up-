import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Find the user-service folder
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Load .env file
load_dotenv(os.path.join(BASE_DIR, ".env"))

# Read database URL
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL not found!")

if os.getenv("RUNNING_IN_DOCKER") == "true":
    from sqlalchemy.engine import make_url

    DATABASE_URL = make_url(DATABASE_URL).set(
        host="host.docker.internal"
    ).render_as_string(hide_password=False)

print("Database driver:", DATABASE_URL.split("://")[0])

# Create database engine
engine = create_engine(DATABASE_URL)

# Create session
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()