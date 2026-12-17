
from fastapi import FastAPI
from app.routes.grouproutes import router
from app.models.group import create_group_tables

app = FastAPI(
    title="CircleUp Group Management Service",
    description="API for managing CircleUp groups",
    version="1.0.0"
)

# Create database tables when application starts
@app.on_event("startup")
def startup():
    create_group_tables()

# Include Group Routes
app.include_router(router)

# Home API
@app.get("/")
def home():
    return {
        "message": "Welcome to CircleUp Group Management Service"
    }
