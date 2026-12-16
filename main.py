
from fastapi import FastAPI
from app.routes.grouproutes import router

app = FastAPI(
    title="CircleUp Group Management Service",
    description="API for managing CircleUp groups",
    version="1.0.0"
)


# Include Group Routes
app.include_router(router)


# Home API
@app.get("/")
def home():
    return {
        "message": "Welcome to CircleUp Group Management Service"
    }
