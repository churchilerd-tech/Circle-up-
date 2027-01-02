import logging
import secrets
import os
import smtplib
from contextlib import asynccontextmanager
from datetime import datetime, timezone, timedelta, date
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, text
from app.utils.email import send_password_reset_email
from app.utils.email import send_email_verification_email
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import engine, Base, SessionLocal
from app.models import user
from app.schemas.user import (
    UserCreate,
    UserResponse,
    UserLogin,
    UserUpdate,
    UserProfileResponse,
    ChangePassword,
    ForgotPassword,
    ResetPassword,
    ResendVerificationRequest,
    EmailVerificationRequest,
    UserRegistrationResponse,
    MessageResponse,
    UserLookupRequest,
    UserLookupResponse,
    TokenRevocationRequest,
    TokenRevocationResponse
)
from app.utils.security import (
    hash_password,
    verify_password,
    create_verification_token,
    hash_verification_token
)
from app.utils.jwt import create_access_token, get_token_payload


logger = logging.getLogger(__name__)

RESET_TOKEN_LIFETIME_MINUTES = 15
PASSWORD_RESET_GENERIC_MESSAGE = (
    "If the email is registered, a password reset link will be sent."
)


# Create database tables
if os.getenv("TESTING") != "true":
    Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(_app):
    grpc_enabled = os.getenv("GRPC_ENABLED", "false").strip().lower()
    if grpc_enabled not in {"true", "false"}:
        raise RuntimeError("GRPC_ENABLED must be either true or false")
    grpc_server = None
    if grpc_enabled == "true":
        setting_names = (
            "GRPC_BIND_ADDRESS",
            "GRPC_SERVER_CERT_PATH",
            "GRPC_SERVER_KEY_PATH",
            "GRPC_ROOT_CA_PATH",
        )
        missing = [name for name in setting_names if not os.getenv(name)]
        if missing:
            raise RuntimeError(
                "Missing required gRPC server settings: " + ", ".join(missing)
            )
        from app.grpc_server import create_user_grpc_server
        grpc_server = create_user_grpc_server(
            os.environ["GRPC_BIND_ADDRESS"],
            os.environ["GRPC_SERVER_CERT_PATH"],
            os.environ["GRPC_SERVER_KEY_PATH"],
            os.environ["GRPC_ROOT_CA_PATH"],
        )
        grpc_server.start()
        logger.info("User Service gRPC server started on configured address")
    else:
        logger.info("User Service gRPC server is disabled")
    try:
        yield
    finally:
        if grpc_server is not None:
            grpc_server.stop(grace=5).wait()


# Initialize FastAPI
app = FastAPI(
    title="CircleUp User Service",
    description=(
        "User registration, email verification, profile, and "
        "Bearer-token authentication APIs."
    ),
    version="1.0.0",
    docs_url="/docs",
    openapi_url="/openapi.json",
    root_path="/users",
    lifespan=lifespan
)

def configured_cors_origins():
    if "CORS_ORIGINS" not in os.environ:
        return [
            "http://localhost:5173",
            "http://localhost:5174",
        ]

    origins = [
        origin.strip()
        for origin in os.environ["CORS_ORIGINS"].split(",")
        if origin.strip()
    ]
    if "*" in origins:
        raise ValueError("CORS_ORIGINS must contain explicit origins, not '*'.")

    return origins


cors_origins = configured_cors_origins()

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=os.getenv("CORS_ALLOW_CREDENTIALS", "false").lower() == "true",
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"]
)


def _configured_frontend_url(name: str) -> str:
    """Return a configured frontend URL without accidental surrounding quotes.

    Values loaded from env files can keep literal quotes around the URL
    (``"http://localhost:5173/#reset-password"``). A link built from such a
    value would start with a stray quote character, so normalise it here.
    """
    raw = os.getenv(name)
    if not raw and name == "FRONTEND_RESET_URL":
        raw = "http://localhost:5173/#reset-password"
    if not raw:
        return ""
    value = raw.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        value = value[1:-1].strip()
    return value.strip("'\"")


def _build_hash_link(frontend_url: str, token: str, default_route: str) -> str:
    parsed_url = urlsplit(frontend_url)
    query = [
        (key, value)
        for key, value in parse_qsl(parsed_url.query, keep_blank_values=True)
        if key != "token"
    ]
    route, _, fragment_query = parsed_url.fragment.partition("?")
    fragment_params = [
        (key, value)
        for key, value in parse_qsl(fragment_query, keep_blank_values=True)
        if key != "token"
    ]
    fragment_params.append(("token", token))
    fragment = f"{route or default_route}?{urlencode(fragment_params)}"

    return urlunsplit((
        parsed_url.scheme,
        parsed_url.netloc,
        parsed_url.path,
        urlencode(query),
        fragment,
    ))


def build_verification_link(frontend_url: str, token: str) -> str:
    return _build_hash_link(frontend_url.strip().strip("'\""), token, "status-page")


def build_reset_link(frontend_url: str, token: str) -> str:
    return _build_hash_link(frontend_url.strip().strip("'\""), token, "reset-password")


# HTTP Bearer authentication
oauth2_scheme = HTTPBearer()

# Internal service authentication
def verify_internal_api_key(
    x_internal_api_key: str = Header(...)
):
    internal_api_key = os.getenv("INTERNAL_API_KEY")

    if not internal_api_key:
        raise HTTPException(
            status_code=500,
            detail="Internal API key is not configured"
        )

    if not secrets.compare_digest(
        x_internal_api_key,
        internal_api_key
    ):
        raise HTTPException(
            status_code=403,
            detail="Invalid internal API key"
        )

    return True


# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# JWT verification dependency
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    token = credentials.credentials

    payload = get_token_payload(token)

    if payload is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    user_id = payload.get("sub")
    token_id = payload.get("jti")
    token_version = payload.get("token_version")

    if user_id is None or token_id is None or token_version is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid token"
        )

    try:
        user_record = db.query(user.User).filter(
            user.User.id == int(user_id)
        ).first()
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=401,
            detail="Invalid token"
        )

    if user_record is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid token"
        )

    if token_version != user_record.token_version:
        raise HTTPException(
            status_code=401,
            detail="Token is no longer valid. Please login again."
        )

    revoked = db.execute(
        text(
            "SELECT id FROM revoked_tokens WHERE token_id = :token_id"
        ),
        {"token_id": token_id}
    ).fetchone()

    if revoked:
        raise HTTPException(
            status_code=401,
            detail="Token has been revoked"
        )

    return user_id


# Logout API
@app.post("/logout")
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user)
):
    token = credentials.credentials

    payload = get_token_payload(token)

    token_id = payload.get("jti")
    expires_at = datetime.fromtimestamp(
        payload.get("exp"),
        tz=timezone.utc
    )

    db.execute(
        text("""
            INSERT INTO revoked_tokens (token_id, expires_at)
            VALUES (:token_id, :expires_at)
        """),
        {
            "token_id": token_id,
            "expires_at": expires_at
        }
    )

    db.commit()

    return {
        "message": "Logged out successfully"
    }


# Home API
@app.get("/")
def home():
    return {
        "message": "Welcome to CircleUp User Service!"
    }


# Health Check API
@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


# Database Connection Test
@app.get("/db-test")
def test_database():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "success",
            "message": "PostgreSQL connected successfully!"
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Database connection failed"
        )


# User Registration API
# User Registration API
@app.post(
    "/register",
    response_model=UserRegistrationResponse,
    summary="Register a new user",
    responses={
        400: {"description": "Email already registered or invalid age requirements"},
        503: {"description": "Email service configuration or delivery failure"}
    }
)
def register_user(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    existing_user = db.query(user.User).filter(
        user.User.email == user_data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    # Calculate user's age
    today = date.today()
    age = today.year - user_data.dob.year

    if (today.month, today.day) < (
        user_data.dob.month, user_data.dob.day
    ):
        age -= 1

    # Require parent email for users below 18
    if age < 18 and not user_data.parent_email:
        raise HTTPException(
            status_code=400,
            detail="Parent or guardian email is required for users under 18"
        )

    # Prevent using the same email
    if user_data.parent_email and (
        user_data.parent_email.lower() == user_data.email.lower()
    ):
        raise HTTPException(
            status_code=400,
            detail="Parent email must be different from user email"
        )

    hashed_password = hash_password(user_data.password)

    new_user = user.User(
        username=user_data.username,
        email=user_data.email,
        parent_email=user_data.parent_email,
        password=hashed_password,
        dob=user_data.dob,
        email_verified=False,
        privacy={}
    )

    verification_token = create_verification_token()
    new_user.verification_token_hash = hash_verification_token(
        verification_token
    )
    new_user.verification_token_expires_at = (
        datetime.now(timezone.utc) + timedelta(hours=24)
    )
    new_user.verification_email_sent_at = datetime.now(timezone.utc)

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    email_sent = True
    try:
        frontend_verify_url = _configured_frontend_url("FRONTEND_VERIFY_URL")
        if not frontend_verify_url:
            raise RuntimeError("FRONTEND_VERIFY_URL is not configured")

        verification_link = build_verification_link(
            frontend_verify_url,
            verification_token
        )
        send_email_verification_email(
            new_user.email,
            verification_link
        )
    except (RuntimeError, smtplib.SMTPException, OSError):
        email_sent = False

    message = (
        "Registration successful. Please verify your email address."
        if email_sent
        else (
            "Registration successful, but the verification email could not "
            "be sent. Use resend-verification to try again."
        )
    )

    return {
        "id": new_user.id,
        "username": new_user.username,
        "email": new_user.email,
        "email_verified": new_user.email_verified,
        "email_sent": email_sent,
        "message": message
    }

# Internal Registered Email Lookup API
# Internal Registered Email Lookup API
@app.post(
    "/internal/users/lookup",
    response_model=UserLookupResponse
)
def lookup_registered_email(
    request: UserLookupRequest,
    db: Session = Depends(get_db),
    authorized: bool = Depends(verify_internal_api_key)
):
    existing_user = db.query(user.User).filter(
        user.User.email == request.email
    ).first()

    if not existing_user:
        return {
            "registered": False
        }

    # Calculate user's age
    today = date.today()
    age = today.year - existing_user.dob.year

    if (today.month, today.day) < (
        existing_user.dob.month,
        existing_user.dob.day
    ):
        age -= 1

    return {
        "registered": True,
        "user_id": existing_user.id,
        "email": existing_user.email,
        "age": age,
        "parent_email": existing_user.parent_email
    }

# User Login API
@app.post("/login")
def login_user(
    user_data: UserLogin,
    db: Session = Depends(get_db)
):
    existing_user = db.query(user.User).filter(
        user.User.email == user_data.email
    ).first()

    if not existing_user or not verify_password(
        user_data.password,
        existing_user.password
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if not existing_user.email_verified:
        raise HTTPException(
            status_code=403,
            detail="Email verification pending"
        )

    access_token = create_access_token(
        data={
            "sub": str(existing_user.id),
            "token_version": existing_user.token_version
        }
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


def _verify_email_token(token: str, db: Session):
    token_hash = hash_verification_token(token)
    current_user = db.query(user.User).filter(
        user.User.verification_token_hash == token_hash
    ).first()

    if not current_user:
        raise HTTPException(
            status_code=400,
            detail="Invalid verification token"
        )

    # A mail security scanner or a second click can submit the same link
    # after the account has already been verified. Keep the one-way token
    # hash so that this replay is idempotent instead of showing a false error.
    if current_user.email_verified:
        return {
            "message": "Email verified successfully"
        }

    if (
        current_user.verification_token_expires_at is None
        or current_user.verification_token_expires_at
        <= datetime.now(timezone.utc)
    ):
        raise HTTPException(
            status_code=400,
            detail="Verification token has expired"
        )

    current_user.email_verified = True
    db.commit()

    return {
        "message": "Email verified successfully"
    }


@app.get(
    "/verify-email",
    response_model=MessageResponse,
    summary="Verify a user's email address",
    responses={
        400: {"description": "Invalid, expired, or already-used verification token"}
    }
)
def verify_email(
    token: str,
    db: Session = Depends(get_db)
):
    return _verify_email_token(token, db)


@app.post(
    "/verify-email",
    response_model=MessageResponse,
    summary="Verify a user's email address without putting the token in the request URL",
    responses={
        400: {"description": "Invalid, expired, or already-used verification token"}
    }
)
def verify_email_post(
    request: EmailVerificationRequest,
    db: Session = Depends(get_db)
):
    return _verify_email_token(request.token, db)


@app.post(
    "/resend-verification",
    response_model=MessageResponse,
    summary="Resend an email verification link",
    responses={
        429: {"description": "Verification email was sent too recently"},
        503: {"description": "Email delivery failed"}
    }
)
def resend_verification(
    request: ResendVerificationRequest,
    db: Session = Depends(get_db)
):
    current_user = db.query(user.User).filter(
        user.User.email == request.email
    ).first()

    if not current_user:
        return {
            "message": (
                "If the email is registered and unverified, "
                "a verification link will be sent."
            )
        }

    if current_user.email_verified:
        return {
            "message": "Email is already verified"
        }

    now = datetime.now(timezone.utc)
    if (
        current_user.verification_email_sent_at is not None
        and current_user.verification_email_sent_at
        > now - timedelta(minutes=1)
    ):
        raise HTTPException(
            status_code=429,
            detail="Please wait before requesting another verification email"
        )

    verification_token = create_verification_token()
    current_user.verification_token_hash = hash_verification_token(
        verification_token
    )
    current_user.verification_token_expires_at = (
        now + timedelta(hours=24)
    )
    current_user.verification_email_sent_at = now
    db.commit()

    frontend_verify_url = _configured_frontend_url("FRONTEND_VERIFY_URL")
    if not frontend_verify_url:
        raise HTTPException(
            status_code=503,
            detail="Email verification is not configured"
        )

    verification_link = build_verification_link(
        frontend_verify_url,
        verification_token
    )

    try:
        send_email_verification_email(
            current_user.email,
            verification_link
        )
    except (RuntimeError, smtplib.SMTPException, OSError):
        raise HTTPException(
            status_code=503,
            detail="Unable to send verification email"
        )

    return {
        "message": "Verification email sent"
    }


# Protected User Profile API
@app.get("/profile", response_model=UserProfileResponse)
def get_user_profile(
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    current_user = db.query(user.User).filter(
        user.User.id == int(user_id)
    ).first()

    if not current_user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    return current_user


# Update User Profile API
@app.put("/profile", response_model=UserResponse)
def update_user_profile(
    user_data: UserUpdate,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    current_user = db.query(user.User).filter(
        user.User.id == int(user_id)
    ).first()

    if not current_user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    update_data = user_data.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No fields provided for update"
        )

    for field, value in update_data.items():
        setattr(current_user, field, value)

    db.commit()
    db.refresh(current_user)

    return current_user


# Change Password API
@app.put("/change-password")
def change_password(
    password_data: ChangePassword,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    current_user = db.query(user.User).filter(
        user.User.id == int(user_id)
    ).first()

    if not current_user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if not verify_password(
        password_data.current_password,
        current_user.password
    ):
        raise HTTPException(
            status_code=400,
            detail="Current password is incorrect"
        )

    if len(password_data.new_password) < 8:
        raise HTTPException(
            status_code=400,
            detail="New password must contain at least 8 characters"
        )

    current_user.password = hash_password(
        password_data.new_password
    )
    current_user.token_version += 1

    db.commit()

    return {
        "message": "Password changed successfully"
    }


# Forgot Password API
@app.post("/forgot-password")
def forgot_password(
    request: ForgotPassword,
    db: Session = Depends(get_db)
):
    existing_user = db.query(user.User).filter(
        func.lower(user.User.email) == request.email.lower()
    ).first()

    if not existing_user:
        return {"message": PASSWORD_RESET_GENERIC_MESSAGE}

    # Generate secure reset token
    reset_token = secrets.token_urlsafe(32)

    # Store hashed token
    existing_user.reset_token_hash = hash_password(reset_token)

    # Set expiry to 15 minutes
    existing_user.reset_token_expires_at = (
        datetime.now(timezone.utc)
        + timedelta(minutes=RESET_TOKEN_LIFETIME_MINUTES)
    )

    db.commit()

    # Create password reset link
    try:
        frontend_url = _configured_frontend_url("FRONTEND_RESET_URL")
        if not frontend_url:
            raise RuntimeError("FRONTEND_RESET_URL is not configured")

        reset_link = build_reset_link(frontend_url, reset_token)
        send_password_reset_email(existing_user.email, reset_link)
    except (RuntimeError, smtplib.SMTPException, OSError, ValueError) as exc:
        # Do not log the recipient, reset link, token, or exception text. SMTP
        # exceptions can include the rejected address in their message.
        logger.warning(
            "Password reset email delivery failed; error_type=%s",
            type(exc).__name__,
        )
        existing_user.reset_token_hash = None
        existing_user.reset_token_expires_at = None
        db.commit()

    # Keep this response identical for registered and unknown addresses.
    return {"message": PASSWORD_RESET_GENERIC_MESSAGE}


# Reset Password API
@app.post("/reset-password")
def reset_password(
    request: ResetPassword,
    db: Session = Depends(get_db)
):
    if len(request.new_password) < 8:
        raise HTTPException(
            status_code=400,
            detail="New password must contain at least 8 characters"
        )

    # Find user with matching reset token
    users = db.query(user.User).filter(
        user.User.reset_token_hash.isnot(None)
    ).all()

    current_user = None

    for existing_user in users:
        if verify_password(
            request.token,
            existing_user.reset_token_hash
        ):
            current_user = existing_user
            break

    if not current_user:
        raise HTTPException(
            status_code=400,
            detail="Invalid reset token"
        )

    # Check reset token expiry
    if (
        current_user.reset_token_expires_at is None
        or current_user.reset_token_expires_at <= datetime.now(timezone.utc)
    ):
        current_user.reset_token_hash = None
        current_user.reset_token_expires_at = None
        db.commit()
        raise HTTPException(
            status_code=400,
            detail="Reset token has expired. Request a new password reset link."
        )

    # Update password
    current_user.password = hash_password(
        request.new_password
    )

    # Invalidate all previously issued access tokens
    current_user.token_version += 1

    # Clear reset token
    current_user.reset_token_hash = None
    current_user.reset_token_expires_at = None

    db.commit()

    return {
        "message": "Password reset successfully. Please login again."
    }

@app.post(
    "/auth/check-revocation",
    response_model=TokenRevocationResponse
)
def check_token_revocation(
    request: TokenRevocationRequest,
    db: Session = Depends(get_db),
    authorized: bool = Depends(verify_internal_api_key)
):
    try:
        try:
            user_id = int(request.sub)
        except ValueError:
            return {"valid": False}

        user_record = db.query(user.User).filter(
            user.User.id == user_id
        ).first()

        if user_record is None:
            return {"valid": False}

        if user_record.token_version != request.token_version:
            return {"valid": False}

        revoked = db.execute(
            text("""
                SELECT id
                FROM revoked_tokens
                WHERE token_id = :jti
            """),
            {"jti": request.jti}
        ).fetchone()

        if revoked:
            return {"valid": False}

        return {"valid": True}

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to validate token. Database unavailable."
        )
