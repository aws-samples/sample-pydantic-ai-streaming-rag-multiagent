"""
Unit tests for the WebSocket connection manager Lambda ($connect authentication).

These tests cover the JWT validation on the $connect route: a connection must be
rejected with 401 unless the token is a valid, unexpired Cognito JWT issued by the
configured user pool. They also cover the fail-closed behaviour when the user pool
is not configured.
"""
import importlib.util
import os
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

HANDLER_PATH = (
    Path(__file__).resolve().parents[2] / "lambda" / "websocket_manager" / "handler.py"
)
USER_POOL_ID = "us-east-1_TestPool1"
REGION = "us-east-1"
ISSUER = f"https://cognito-idp.{REGION}.amazonaws.com/{USER_POOL_ID}"


@pytest.fixture(scope="module")
def signing_key():
    """RSA key pair standing in for the Cognito signing key."""
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture(scope="module")
def other_key():
    """A different key pair, to model a token signed by an attacker."""
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _load_handler(user_pool_id):
    """Load handler.py fresh with the given USER_POOL_ID and a mocked DynamoDB."""
    env = {
        "CONNECTIONS_TABLE_NAME": "test-connections",
        "AWS_REGION": REGION,
        "AWS_DEFAULT_REGION": REGION,
    }
    if user_pool_id:
        env["USER_POOL_ID"] = user_pool_id
    table = MagicMock()
    resource = MagicMock()
    resource.Table.return_value = table
    with patch.dict(os.environ, env, clear=False):
        if not user_pool_id:
            os.environ.pop("USER_POOL_ID", None)
        with patch("boto3.resource", return_value=resource):
            spec = importlib.util.spec_from_file_location("ws_handler_under_test", HANDLER_PATH)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
    return module, table


@pytest.fixture
def handler(signing_key):
    """Handler configured with a user pool; JWKS lookup returns our test public key."""
    module, table = _load_handler(USER_POOL_ID)

    class _FakeSigningKey:
        key = signing_key.public_key()

    fake_jwks = MagicMock()
    fake_jwks.get_signing_key_from_jwt.return_value = _FakeSigningKey()
    with patch.object(module, "PyJWKClient", return_value=fake_jwks):
        yield module, table


def _event(token=None, route="$connect"):
    params = {"token": token} if token is not None else None
    return {
        "requestContext": {
            "routeKey": route,
            "connectionId": "conn-123",
            "requestTimeEpoch": 1700000000000,
        },
        "queryStringParameters": params,
    }


def _token(key, **overrides):
    now = int(time.time())
    claims = {
        "sub": "user-sub-1",
        "iss": ISSUER,
        "token_use": "access",
        "username": "alice",
        "iat": now,
        "exp": now + 600,
    }
    claims.update(overrides)
    pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    return jwt.encode(claims, pem, algorithm="RS256", headers={"kid": "test-kid"})


@pytest.mark.unit
def test_valid_token_is_accepted_and_identity_stored(handler, signing_key):
    module, table = handler
    resp = module.lambda_handler(_event(_token(signing_key)), None)
    assert resp["statusCode"] == 200
    item = table.put_item.call_args.kwargs["Item"]
    assert item["connectionId"] == "conn-123"
    assert item["userId"] == "user-sub-1"
    assert item["username"] == "alice"


@pytest.mark.unit
@pytest.mark.parametrize("bad_token", ["a", "abc", "not.a.jwt", "x.y.z", "Bearer abc"])
def test_arbitrary_non_empty_token_is_rejected(handler, bad_token):
    """Regression test: any non-empty string used to be accepted."""
    module, table = handler
    resp = module.lambda_handler(_event(bad_token), None)
    assert resp["statusCode"] == 401
    table.put_item.assert_not_called()


@pytest.mark.unit
@pytest.mark.parametrize("missing", [None, ""])
def test_missing_or_empty_token_is_rejected(handler, missing):
    module, table = handler
    resp = module.lambda_handler(_event(missing), None)
    assert resp["statusCode"] == 401
    table.put_item.assert_not_called()


@pytest.mark.unit
def test_token_signed_with_wrong_key_is_rejected(handler, other_key):
    module, table = handler
    resp = module.lambda_handler(_event(_token(other_key)), None)
    assert resp["statusCode"] == 401
    table.put_item.assert_not_called()


@pytest.mark.unit
def test_expired_token_is_rejected(handler, signing_key):
    module, table = handler
    now = int(time.time())
    token = _token(signing_key, iat=now - 7200, exp=now - 3600)
    resp = module.lambda_handler(_event(token), None)
    assert resp["statusCode"] == 401
    table.put_item.assert_not_called()


@pytest.mark.unit
def test_token_from_another_issuer_is_rejected(handler, signing_key):
    module, table = handler
    token = _token(signing_key, iss="https://cognito-idp.us-east-1.amazonaws.com/us-east-1_Other")
    resp = module.lambda_handler(_event(token), None)
    assert resp["statusCode"] == 401
    table.put_item.assert_not_called()


@pytest.mark.unit
def test_token_without_expiry_is_rejected(handler, signing_key):
    module, table = handler
    pem = signing_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    token = jwt.encode(
        {"sub": "u", "iss": ISSUER, "token_use": "access"}, pem, algorithm="RS256"
    )
    resp = module.lambda_handler(_event(token), None)
    assert resp["statusCode"] == 401
    table.put_item.assert_not_called()


@pytest.mark.unit
def test_unexpected_token_use_is_rejected(handler, signing_key):
    module, table = handler
    resp = module.lambda_handler(_event(_token(signing_key, token_use="refresh")), None)
    assert resp["statusCode"] == 401
    table.put_item.assert_not_called()


@pytest.mark.unit
def test_hs256_token_is_rejected(handler):
    """Only RS256 is allowed, so a symmetric-key (HS256) token must not pass."""
    module, table = handler
    now = int(time.time())
    forged = jwt.encode(
        {"sub": "evil", "iss": ISSUER, "token_use": "access", "exp": now + 600},
        "attacker-chosen-secret-0123456789abcdef",
        algorithm="HS256",
    )
    resp = module.lambda_handler(_event(forged), None)
    assert resp["statusCode"] == 401
    table.put_item.assert_not_called()


@pytest.mark.unit
def test_connect_fails_closed_when_user_pool_not_configured():
    """With no USER_POOL_ID the handler must reject, not silently allow."""
    module, table = _load_handler(None)
    resp = module.lambda_handler(_event("anything"), None)
    assert resp["statusCode"] in (401, 500)
    assert resp["statusCode"] != 200
    table.put_item.assert_not_called()


@pytest.mark.unit
def test_disconnect_still_works(handler):
    module, table = handler
    resp = module.lambda_handler(_event(route="$disconnect"), None)
    assert resp["statusCode"] == 200
    table.delete_item.assert_called_once_with(Key={"connectionId": "conn-123"})
