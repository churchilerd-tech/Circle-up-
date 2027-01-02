import json
import unittest
from pathlib import Path
from unittest.mock import patch

from apisix.provision_routes import apply_manifest, load_manifest


class MockResponse:
    status = 201

    def __enter__(self):
        return self

    def __exit__(self, _exc_type, _exc_value, _traceback):
        return False


class RouteManifestTests(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = load_manifest()
        self.upstreams = {
            upstream["id"]: upstream
            for upstream in self.manifest["upstreams"]
        }
        self.routes = {
            route["id"]: route
            for route in self.manifest["routes"]
        }

    def test_upstreams_use_service_dns_http_ports_and_health_paths(self) -> None:
        self.assertEqual(
            self.upstreams["circleup-user-service"]["nodes"],
            {"user-service:8000": 1},
        )
        self.assertEqual(
            self.upstreams["circleup-collaboration-service"]["nodes"],
            {"collaboration-service:8000": 1},
        )
        self.assertEqual(
            self.upstreams["circleup-group-service"]["nodes"],
            {"group-service:8005": 1},
        )
        expected_health_paths = {
            "circleup-user-service": "/health",
            "circleup-collaboration-service": "/health",
            "circleup-group-service": "/",
        }
        for upstream in self.manifest["upstreams"]:
            self.assertEqual(upstream["scheme"], "http")
            self.assertEqual(
                upstream["checks"]["active"]["http_path"],
                expected_health_paths[upstream["id"]],
            )
            self.assertNotIn(":50051", str(upstream["nodes"]))

    def test_user_route_allowlists_public_api_and_preserves_backend_auth(self):
        user_route = self.routes["1"]
        self.assertIn("/users/profile", user_route["uris"])
        self.assertIn("/users/reset-password", user_route["uris"])
        self.assertNotIn("/users/db-test", user_route["uris"])
        self.assertNotIn("/users/internal/users/lookup", user_route["uris"])
        self.assertNotIn("/users/auth/check-revocation", user_route["uris"])
        self.assertEqual(
            user_route["plugins"]["proxy-rewrite"]["regex_uri"],
            ["^/users/(.*)", "/$1"],
        )
        self.assertNotIn("jwt-auth", user_route.get("plugins", {}))
        self.assertNotIn("headers", user_route["plugins"]["proxy-rewrite"])

    def test_collaboration_route_uses_existing_paths_only(self):
        collaboration_route = self.routes["2"]
        self.assertEqual(
            collaboration_route["uris"],
            [
                "/expenses",
                "/expenses/*",
                "/events",
                "/events/*",
                "/auth/me",
                "/health",
            ],
        )
        self.assertNotIn("/db-check", collaboration_route["uris"])
        self.assertNotIn("jwt-auth", collaboration_route.get("plugins", {}))

    def test_all_routes_reference_declared_upstreams(self):
        upstream_ids = set(self.upstreams)
        self.assertTrue(
            all(route["upstream_id"] in upstream_ids for route in self.routes.values())
        )
        serialized = json.dumps(self.manifest)
        self.assertNotIn("private.pem", serialized)
        self.assertNotIn("private_key", serialized)

    def test_apply_sends_upstreams_before_routes_with_admin_key_header(self):
        with patch(
            "apisix.provision_routes.urlopen",
            return_value=MockResponse(),
        ) as open_url:
            apply_manifest(
                self.manifest,
                "http://127.0.0.1:9180/",
                "test-only-admin-key",
            )

        self.assertEqual(
            open_url.call_count,
            len(self.manifest["upstreams"]) + len(self.manifest["routes"]),
        )
        first_request = open_url.call_args_list[0].args[0]
        self.assertTrue(
            first_request.full_url.endswith(
                "/apisix/admin/upstreams/circleup-user-service"
            )
        )
        self.assertEqual(first_request.method, "PUT")
        headers = {
            name.lower(): value
            for name, value in first_request.header_items()
        }
        self.assertEqual(headers["x-api-key"], "test-only-admin-key")
        self.assertNotIn("id", json.loads(first_request.data))

    def test_apply_requires_admin_key(self):
        with self.assertRaisesRegex(ValueError, "APISIX_ADMIN_KEY"):
            apply_manifest(
                self.manifest,
                "http://127.0.0.1:9180",
                "",
            )


if __name__ == "__main__":
    unittest.main()
