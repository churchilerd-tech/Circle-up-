
import grpc
import pytest

from app.grpc import server


class FakeContext:
    def __init__(self, identity_key=None, identities=None):
        self.identity_key = identity_key
        self.identities = identities or []
        self.code = None
        self.details = None

    def peer_identity_key(self):
        return self.identity_key

    def peer_identities(self):
        return self.identities

    def abort(self, code, details):
        self.code = code
        self.details = details
        raise RuntimeError(details)


def test_authorize_client_allows_valid_identity():
    context = FakeContext(
        identity_key="x509_subject_alternative_name",
        identities=["spiffe://circleup.local/service/messaging-service"]
    )

    server._authorize_client(
        context,
        {"spiffe://circleup.local/service/messaging-service"}
    )


def test_authorize_client_allows_bytes_identity():
    context = FakeContext(
        identity_key="x509_subject_alternative_name",
        identities=[
            b"spiffe://circleup.local/service/messaging-service"
        ]
    )

    server._authorize_client(
        context,
        {"spiffe://circleup.local/service/messaging-service"}
    )


def test_authorize_client_rejects_missing_identity_key():
    context = FakeContext(
        identity_key=None,
        identities=[]
    )

    with pytest.raises(RuntimeError):
        server._authorize_client(
            context,
            {"spiffe://circleup.local/service/messaging-service"}
        )

    assert context.code == grpc.StatusCode.UNAUTHENTICATED


def test_authorize_client_rejects_wrong_identity_key():
    context = FakeContext(
        identity_key="x509_common_name",
        identities=["spiffe://circleup.local/service/messaging-service"]
    )

    with pytest.raises(RuntimeError):
        server._authorize_client(
            context,
            {"spiffe://circleup.local/service/messaging-service"}
        )

    assert context.code == grpc.StatusCode.UNAUTHENTICATED


def test_authorize_client_rejects_unauthorized_identity():
    context = FakeContext(
        identity_key="x509_subject_alternative_name",
        identities=["spiffe://circleup.local/service/unknown-service"]
    )

    with pytest.raises(RuntimeError):
        server._authorize_client(
            context,
            {"spiffe://circleup.local/service/messaging-service"}
        )

    assert context.code == grpc.StatusCode.PERMISSION_DENIED


def test_authorize_client_rejects_empty_identities():
    context = FakeContext(
        identity_key="x509_subject_alternative_name",
        identities=[]
    )

    with pytest.raises(RuntimeError):
        server._authorize_client(
            context,
            {"spiffe://circleup.local/service/messaging-service"}
        )

    assert context.code == grpc.StatusCode.PERMISSION_DENIED


def test_allowed_client_identities_parses_multiple_values(monkeypatch):
    monkeypatch.setenv(
        "GRPC_ALLOWED_CLIENT_SAN_URIS",
        "spiffe://service-a, spiffe://service-b"
    )

    assert server._allowed_client_identities() == {
        "spiffe://service-a",
        "spiffe://service-b"
    }


def test_allowed_client_identities_rejects_empty_configuration(monkeypatch):
    monkeypatch.setenv("GRPC_ALLOWED_CLIENT_SAN_URIS", " , ")

    with pytest.raises(RuntimeError):
        server._allowed_client_identities()


def test_allowed_client_identities_rejects_missing_configuration(monkeypatch):
    monkeypatch.delenv("GRPC_ALLOWED_CLIENT_SAN_URIS", raising=False)

    with pytest.raises(RuntimeError):
        server._allowed_client_identities()
