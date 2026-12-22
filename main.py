
from fastapi import FastAPI
from app.routes.group_creation import router as create_router
from app.routes.add_member import router as member_router
from app.routes.view_groups import router as view_groups_router
from app.routes import view_group_details
from app.routes import remove_member
from app.routes import transfer_ownership
from app.routes import leave_group
from app.routes import update_group
from app.routes import delete_group

app = FastAPI(
    title="CircleUp Group Management Service",
    description="API for managing CircleUp groups",
    version="1.0.0"
)

app.include_router(create_router)
app.include_router(member_router)
app.include_router(view_groups_router)
app.include_router(view_group_details.router)
app.include_router(remove_member.router)
app.include_router(transfer_ownership.router)
app.include_router(leave_group.router)
app.include_router(update_group.router)
app.include_router(delete_group.router)

@app.get("/")
def home():
    return {
        "message": "Welcome to CircleUp Group Management Service"
    }
