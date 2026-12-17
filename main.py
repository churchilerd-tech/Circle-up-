
from fastapi import FastAPI
from app.routes.group_creation import router as create_router
from app.routes.add_member import router as member_router
app = FastAPI(
    title="CircleUp Group Management Service",
    description="API for managing CircleUp groups",
    version="1.0.0"
)

# Include Group Creation Route
app.include_router(create_router)
app.include_router(member_router)
# Home API
@app.get("/")
def home():
    return {
        "message": "Welcome to CircleUp Group Management Service"
    }
