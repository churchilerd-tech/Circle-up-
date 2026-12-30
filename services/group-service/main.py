import os
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.routes.group.group_creation import router as create_router
from app.routes.group.view_groups import router as view_groups_router
from app.routes.group import view_group_details
from app.routes.group import update_group
from app.routes.group import delete_group

from app.routes.members import remove_member
from app.routes.members import leave_group
from app.routes.members import promote_member
from app.routes.members import demote_owner

from app.routes.invitations.send_invitation import router as invitation_router
from app.routes.invitations.parent_approval import router as parent_approval_router
from app.routes.invitations.respond_invitation import router as respond_invitation_router
from app.routes.invitations.view_received_invitations import router as received_invitations_router
from app.routes.invitations.view_parent_requests import router as parent_requests_router
from app.routes.group.group_settings import router as group_settings_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    grpc_server = None

    if os.getenv("GRPC_ENABLED", "false").lower() == "true":
        from app.grpc.server import create_group_grpc_server

        grpc_server = create_group_grpc_server()
        grpc_server.start()

    try:
        yield
    finally:
        if grpc_server is not None:
            grpc_server.stop(grace=5).wait()


app = FastAPI(
    title="CircleUp Group Management Service",
    description="API for managing CircleUp groups",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(create_router)
app.include_router(view_groups_router)
app.include_router(view_group_details.router)
app.include_router(update_group.router)
app.include_router(delete_group.router)

app.include_router(remove_member.router)
app.include_router(leave_group.router)
app.include_router(promote_member.router)
app.include_router(demote_owner.router)

app.include_router(invitation_router)
app.include_router(parent_approval_router)
app.include_router(respond_invitation_router)
app.include_router(received_invitations_router)
app.include_router(parent_requests_router)
app.include_router(group_settings_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to CircleUp Group Management Service"
    }
