import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # Service configuration
    SERVICE_NAME: str = os.getenv("SERVICE_NAME", "call-service")

    REST_PORT: int = int(os.getenv("REST_PORT", "8003"))
    GRPC_PORT: int = int(os.getenv("GRPC_PORT", "50056"))

    # User Service configuration
    USER_SERVICE_GRPC_ADDRESS: str = os.getenv(
        "USER_SERVICE_GRPC_ADDRESS",
        "localhost:50051"
    )

    USER_SERVICE_URL: str = os.getenv(
        "USER_SERVICE_URL",
        "http://localhost:8000"
    )

    INTERNAL_API_KEY: str = os.getenv("INTERNAL_API_KEY", "")

    # Groups Service configuration
    GROUP_SERVICE_GRPC_ADDRESS: str = os.getenv(
        "GROUP_SERVICE_GRPC_ADDRESS",
        "localhost:50052"
    )

    # Notification Service configuration
    NOTIFICATION_SERVICE_GRPC_ADDRESS: str = os.getenv(
        "NOTIFICATION_SERVICE_GRPC_ADDRESS",
        "localhost:50055"
    )

    # JWT authentication
    JWT_PUBLIC_KEY_PATH: str = os.getenv(
        "JWT_PUBLIC_KEY_PATH",
        "app/core/public_key.pem"
    )

    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "RS256")

    # LiveKit configuration
    LIVEKIT_URL: str = os.getenv("LIVEKIT_URL", "")
    LIVEKIT_API_KEY: str = os.getenv("LIVEKIT_API_KEY", "")
    LIVEKIT_API_SECRET: str = os.getenv("LIVEKIT_API_SECRET", "")


settings = Settings()