from src.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_roundtrip():
    hashed = hash_password("strong-password")
    assert hashed != "strong-password"
    assert verify_password("strong-password", hashed)
    assert not verify_password("wrong-password", hashed)


def test_long_password_is_accepted():
    # bcrypt only uses the first 72 bytes.
    hashed = hash_password("a" * 200)
    assert verify_password("a" * 200, hashed)


def test_access_token_roundtrip():
    token = create_access_token({"sub": "user@example.com"})
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == "user@example.com"
    assert "exp" in payload and "iat" in payload


def test_invalid_token_returns_none():
    assert decode_access_token("not-a-jwt") is None
