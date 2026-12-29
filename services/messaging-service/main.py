import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends

from app.core.auth import get_current_user


@asynccontextmanager
async def lifespan(app: FastAPI):
    grpc_server = None

    if os.getenv("GRPC_ENABLED", "false").lower() == "true":
        from app.grpc.server import create_messaging_grpc_server

        grpc_server = create_messaging_grpc_server()
        grpc_server.start()

    try:
        yield
    finally:
        if grpc_server is not None:
            grpc_server.stop(grace=5).wait()


app = FastAPI(
    title="CircleUp Messaging Service",
    description="APIs for private chat, group chat, messages, receipts and user presence.",
    version="1.0.0",
    docs_url="/messaging/docs",
    redoc_url="/messaging/redoc",
    openapi_url="/messaging/openapi.json",
    lifespan=lifespan,
)


@app.get("/messaging/")
def root():
    return {
        "message": "CircleUp Messaging Service is running"
    }


@app.get("/messaging/health")
def health_check():
    return {
        "status": "healthy",
        "service": "circleup-messaging-service"
    }


@app.get("/messaging/me")
def get_my_profile(
    current_user: dict = Depends(get_current_user)
):
    return {
        "message": "JWT authentication successful",
        "user": current_user
    }


from app.routes.conversation import router as conversation_router
app.include_router(conversation_router)

from app.routes.message import router as message_router
app.include_router(message_router)

from app.routes.receipt import router as receipt_router
app.include_router(receipt_router)

from app.routes.websocket import router as websocket_router
app.include_router(websocket_router)