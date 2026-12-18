
from fastapi import FastAPI
from app.routes.group_creation import router as create_router
from app.routes.add_member import router as member_router
from app.routes.view_groups import router as view_groups_router
from app.routes import view_group_details
app = FastAPI(
    title="CircleUp Group Management Service",
    description="API for managing CircleUp groups",
    version="1.0.0"
)

app.include_router(create_router)
app.include_router(member_router)
app.include_router(view_groups_router)
app.include_router(view_group_details.router)

@app.get("/")
def home():
    return {
        "message": "Welcome to CircleUp Group Management Service"
    }
