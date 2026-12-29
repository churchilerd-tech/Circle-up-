import asyncio
import os
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock, patch

from fastapi.security import HTTPAuthorizationCredentials

from app import database
from app.utils.jwt import create_access_token, get_token_payload

with patch.object(database.Base.metadata, "create_all"):
    from app import main as user_main


class RestCompatibilityTests(unittest.TestCase):
    def test_existing_auth_routes_remain_registered(self) -> None:
        paths = {route.path for route in user_main.app.routes}

        self.assertTrue(
            {
                "/logout",
                "/register",
                "/login",
                "/profile",
                "/auth/check-revocation",
            }.issubset(paths)
        )

    def test_logout_still_persists_revoked_jti(self) -> None:
        db = Mock()
        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials="test-token",
        )
        expires_at = int(datetime.now(timezone.utc).timestamp()) + 60

        with patch.object(
            user_main,
            "get_token_payload",
            return_value={"jti": "logout-jti", "exp": expires_at},
        ):
            response = user_main.logout(
                credentials=credentials,
                db=db,
                current_user="12",
            )

        self.assertEqual(response, {"message": "Logged out successfully"})
        db.execute.assert_called_once()
        self.assertEqual(
            db.execute.call_args.args[1]["token_id"],
            "logout-jti",
        )
        db.commit.assert_called_once()

    def test_rest_revocation_endpoint_keeps_valid_response_shape(self) -> None:
        db = Mock()
        db.query.return_value.filter.return_value.first.return_value = (
            SimpleNamespace(id=12, token_version=3)
        )
        db.execute.return_value.fetchone.return_value = None

        response = user_main.check_token_revocation(
            request=user_main.TokenRevocationRequest(
                jti="active-jti",
                sub="12",
                token_version=3,
            ),
            db=db,
            authorized=True,
        )

        self.assertEqual(response, {"valid": True})

    def test_fastapi_lifespan_starts_and_stops_grpc_when_enabled(self) -> None:
        server = Mock()
        settings = {
            "GRPC_ENABLED": "true",
            "GRPC_BIND_ADDRESS": "configured-address",
            "GRPC_SERVER_CERT_PATH": "server-cert",
            "GRPC_SERVER_KEY_PATH": "server-key",
            "GRPC_ROOT_CA_PATH": "root-ca",
        }

        with patch.dict(os.environ, settings), patch(
            "app.grpc_server.create_user_grpc_server",
            return_value=server,
        ) as create_server:
            async def run_lifespan() -> None:
                async with user_main.lifespan(user_main.app):
                    pass

            asyncio.run(run_lifespan())

        create_server.assert_called_once_with(
            "configured-address",
            "server-cert",
            "server-key",
            "root-ca",
        )
        server.start.assert_called_once()
        server.stop.assert_called_once_with(grace=5)

    def test_jwt_round_trip_keeps_existing_claims(self) -> None:
        token = create_access_token(
            {
                "sub": "12",
                "token_version": 3,
            }
        )

        payload = get_token_payload(token)

        self.assertEqual(payload["sub"], "12")
        self.assertEqual(payload["token_version"], 3)
        self.assertTrue(payload["jti"])


if __name__ == "__main__":
    unittest.main()
