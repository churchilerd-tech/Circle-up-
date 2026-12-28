from collections.abc import Callable
from datetime import date

import grpc
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import SessionLocal
from app.models.user import User
from app.services.token_validation import is_access_token_valid
from proto.user import user_pb2, user_pb2_grpc

SessionFactory = Callable[[], Session]


class UserServiceServicer(user_pb2_grpc.UserServiceServicer):
    def __init__(self, session_factory: SessionFactory = SessionLocal) -> None:
        self._session_factory = session_factory

    def GetUserById(
        self,
        request: user_pb2.GetUserByIdRequest,
        context: grpc.ServicerContext,
    ) -> user_pb2.UserResponse:
        try:
            user_id = int(request.user_id)
        except (TypeError, ValueError):
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Invalid user ID")

        db = self._session_factory()
        try:
            record = db.query(User).filter(User.id == user_id).first()

            if record is None:
                context.abort(grpc.StatusCode.NOT_FOUND, "User not found")

            return user_pb2.UserResponse(
                user=user_pb2.User(
                    user_id=str(record.id),
                    username=record.username,
                    email=record.email,
                )
            )
        except SQLAlchemyError:
            db.rollback()
            context.abort(
                grpc.StatusCode.UNAVAILABLE,
                "User database is unavailable",
            )
        finally:
            db.close()

    def GetUserByEmail(
        self,
        request: user_pb2.GetUserByEmailRequest,
        context: grpc.ServicerContext,
    ) -> user_pb2.UserResponse:
        email = request.email.strip().lower()

        if not email:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Email is required")

        db = self._session_factory()
        try:
            record = (
                db.query(User)
                .filter(func.lower(User.email) == email)
                .first()
            )

            if record is None:
                context.abort(grpc.StatusCode.NOT_FOUND, "User not found")

            today = date.today()
            age = today.year - record.dob.year
            if (today.month, today.day) < (record.dob.month, record.dob.day):
                age -= 1

            user_data = {
                "user_id": str(record.id),
                "username": record.username,
                "email": record.email,
                "dob": record.dob.isoformat(),
                "age": age,
            }

            if age < 18 and record.parent_email:
                user_data["parent_email"] = record.parent_email

            return user_pb2.UserResponse(
                user=user_pb2.User(**user_data)
            )
        except SQLAlchemyError:
            db.rollback()
            context.abort(
                grpc.StatusCode.UNAVAILABLE,
                "User database is unavailable",
            )
        finally:
            db.close()

    def CheckTokenRevocation(
        self,
        request: user_pb2.CheckTokenRevocationRequest,
        context: grpc.ServicerContext,
    ) -> user_pb2.CheckTokenRevocationResponse:
        db = self._session_factory()
        try:
            valid = is_access_token_valid(
                db,
                jti=request.jti,
                sub=request.sub,
                token_version=request.token_version,
            )
            return user_pb2.CheckTokenRevocationResponse(valid=valid)
        except SQLAlchemyError:
            db.rollback()
            context.abort(
                grpc.StatusCode.UNAVAILABLE,
                "Token validation database is unavailable",
            )
        finally:
            db.close()
