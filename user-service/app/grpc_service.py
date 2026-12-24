from collections.abc import Callable

import grpc
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.user import User
from app.services.token_validation import is_access_token_valid
from proto.user import user_pb2, user_pb2_grpc

SessionFactory = Callable[[], Session]


class UserServiceServicer(user_pb2_grpc.UserServiceServicer):
    def __init__(self, session_factory: SessionFactory = SessionLocal) -> None:
        self._session_factory = session_factory

    def GetUser(
        self,
        request: user_pb2.GetUserRequest,
        context: grpc.ServicerContext,
    ) -> user_pb2.GetUserResponse:
        db = self._session_factory()
        try:
            record = db.query(User).filter(User.id == request.user_id).first()
            if record is None:
                context.abort(grpc.StatusCode.NOT_FOUND, "User not found")

            return user_pb2.GetUserResponse(
                user_id=record.id,
                username=record.username,
                email=record.email,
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
