import os

from dotenv import load_dotenv

# Load environment variables from the service .env file.
load_dotenv()


class Settings:
    # Service configuration
    SERVICE_NAME = os.getenv(
        "SERVICE_NAME",
        "CircleUp Notification Service"
    )

    REST_PORT = int(os.getenv("REST_PORT", "8004"))

    # Database
    DATABASE_URL = os.getenv("DATABASE_URL")

    # User Service
    USER_SERVICE_URL = os.getenv(
        "USER_SERVICE_URL",
        "http://localhost:8000"
    )

    INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY")

    # Notification internal API authentication
    NOTIFICATION_INTERNAL_API_KEY = os.getenv(
        "NOTIFICATION_INTERNAL_API_KEY"
    )

    # JWT configuration
    JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "RS256")

    JWT_PUBLIC_KEY_PATH = os.path.join(
        os.path.dirname(__file__),
        "public_key.pem"
    )

    # Email configuration
    SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USERNAME = os.getenv("SMTP_USERNAME")
    SMTP_APP_PASSWORD = os.getenv("SMTP_APP_PASSWORD")
    EMAIL_FROM = os.getenv("EMAIL_FROM")

    # gRPC configuration
    GRPC_BIND_ADDRESS = os.getenv(
        "GRPC_BIND_ADDRESS",
        "127.0.0.1"
    )

    GRPC_PORT = int(os.getenv("GRPC_PORT", "50055"))

    GRPC_SERVER_CERT = os.getenv("GRPC_SERVER_CERT")
    GRPC_SERVER_KEY = os.getenv("GRPC_SERVER_KEY")
    GRPC_ROOT_CA = os.getenv("GRPC_ROOT_CA")


settings = Settings()
