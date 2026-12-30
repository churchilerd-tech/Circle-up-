import time

import pytest
from jose import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization

from app.core import auth


@pytest.fixture
def rsa_keys(monkeypatch):
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048
    )

    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )

    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )

    monkeypatch.setattr(auth, "PUBLIC_KEY", public_pem.decode())

    return private_pem.decode()


def create_token(private_key, **overrides):
    payload = {
        "sub": "123",
        "jti": "test-token-123",
        "token_version": 0,
        "exp": int(time.time()) + 300
    }
    payload.update(overrides)

    return jwt.encode(payload, private_key, algorithm="RS256")


def test_valid_token(rsa_keys):
    token = create_token(rsa_keys)

    result = auth.decode_access_token(token)

    assert result == {
        "user_id": 123,
        "jti": "test-token-123",
        "token_version": 0
    }


def test_expired_token(rsa_keys):
    token = create_token(rsa_keys, exp=int(time.time()) - 60)

    with pytest.raises(ValueError, match="Invalid or expired token"):
        auth.decode_access_token(token)


def test_invalid_signature(rsa_keys):
    another_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048
    )
    another_private_pem = another_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    ).decode()

    token = create_token(another_private_pem)

    with pytest.raises(ValueError, match="Invalid or expired token"):
        auth.decode_access_token(token)


@pytest.mark.parametrize(
    "claims",
    [
        {"sub": "abc"},
        {"sub": "0"},
        {"jti": ""},
        {"token_version": -1},
        {"token_version": True},
        {"exp": 0},
    ]
)
def test_invalid_claims(rsa_keys, claims):
    token = create_token(rsa_keys, **claims)

    with pytest.raises(ValueError, match="Invalid or expired token"):
        auth.decode_access_token(token)