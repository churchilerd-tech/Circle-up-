from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import engine, Base, SessionLocal
from app.models import user
from app.schemas.user import UserCreate, UserResponse, UserLogin, UserUpdate, UserProfileResponse, ChangePassword
from app.utils.security import hash_password, verify_password
from app.utils.jwt import create_access_token, verify_access_token


# Create database tables
Base.metadata.create_all(bind=engine)


# Initialize FastAPI
app = FastAPI(
    docs_url="/docs",
    openapi_url="/openapi.json",
    root_path="/users"
)


# HTTP Bearer authentication
oauth2_scheme = HTTPBearer()


# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# JWT verification dependency
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(oauth2_scheme)
):
    token = credentials.credentials

    user_id = verify_access_token(token)

    if user_id is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return user_id


# Home API
@app.get("/")
def home():
    return {
        "message": "Welcome to CircleUp User Service!"
    }


# Health check API
@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


# Database connection test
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
@app.post("/register", response_model=UserResponse)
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

    hashed_password = hash_password(user_data.password)

    new_user = user.User(
        username=user_data.username,
        email=user_data.email,
        password=hashed_password,
        dob=user_data.dob
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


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

    access_token = create_access_token(
        data={"sub": str(existing_user.id)}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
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

    current_user.password = hash_password(password_data.new_password)

    db.commit()

    return {
        "message": "Password changed successfully"
    }