from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

SESSION_COOKIE_NAME = "rt_session"
CSRF_COOKIE_NAME = "rt_csrf"
CSRF_HEADER_NAME = "x-csrf-token"
_SCRYPT_N = 16384
_SCRYPT_R = 8
_SCRYPT_P = 1


def generate_csrf_token() -> str:
    """Return a URL-safe random token for double-submit CSRF verification."""
    return secrets.token_urlsafe(32)


def generate_invite_code() -> str:
    """Generate a single-use human-typeable teacher invitation code."""
    return f"RT-TCH-{secrets.token_hex(6).upper()}"


def hash_invite_code(code: str) -> str:
    """Hash a teacher invite code with SHA-256 so plaintext is never stored."""
    normalized = code.strip().upper()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def hash_identifier(value: str) -> str:
    """One-way truncated SHA-256 hash suitable for privacy-safe rate-limit keys."""
    return hashlib.sha256(value.strip().lower().encode("utf-8")).hexdigest()[:16]


def hash_password(password: str) -> str:
    """Hash a password using memory-hard stdlib scrypt with a random 16-byte salt."""
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=_SCRYPT_N, r=_SCRYPT_R, p=_SCRYPT_P
    )
    salt_b64 = base64.b64encode(salt).decode("ascii")
    digest_b64 = base64.b64encode(digest).decode("ascii")
    return f"scrypt${salt_b64}${digest_b64}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a stored scrypt hash in constant time."""
    parts = stored_hash.split("$")
    if len(parts) != 3 or parts[0] != "scrypt":
        return False
    try:
        salt = base64.b64decode(parts[1].encode("ascii"))
        expected = base64.b64decode(parts[2].encode("ascii"))
    except ValueError:
        return False
    derived = hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=_SCRYPT_N, r=_SCRYPT_R, p=_SCRYPT_P
    )
    return hmac.compare_digest(derived, expected)


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    pad = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode((encoded + pad).encode("ascii"))


def create_access_token(
    *,
    user_id: int,
    role: str,
    jti: str,
    secret_key: str,
    ttl_minutes: int,
) -> tuple[str, datetime]:
    """Create an HMAC-SHA256 signed JWT-compatible access token."""
    now = datetime.now(UTC)
    expires_at = now + timedelta(minutes=ttl_minutes)
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": str(user_id),
        "role": role,
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    signing_input = (
        f"{_b64url_encode(json.dumps(header, separators=(',', ':')).encode('utf-8'))}."
        f"{_b64url_encode(json.dumps(payload, separators=(',', ':')).encode('utf-8'))}"
    )
    sig = hmac.new(
        secret_key.encode("utf-8"), signing_input.encode("ascii"), hashlib.sha256
    ).digest()
    return f"{signing_input}.{_b64url_encode(sig)}", expires_at


def decode_access_token(token: str, secret_key: str) -> dict[str, Any] | None:
    """Validate signature and expiry of a signed token; return claims or None."""
    parts = token.split(".")
    if len(parts) != 3:
        return None
    signing_input = f"{parts[0]}.{parts[1]}"
    expected_sig = hmac.new(
        secret_key.encode("utf-8"), signing_input.encode("ascii"), hashlib.sha256
    ).digest()
    try:
        provided_sig = _b64url_decode(parts[2])
    except ValueError:
        return None
    if not hmac.compare_digest(provided_sig, expected_sig):
        return None
    try:
        payload = json.loads(_b64url_decode(parts[1]).decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(payload, dict):
        return None
    exp = payload.get("exp")
    if not isinstance(exp, int) or datetime.now(UTC).timestamp() >= exp:
        return None
    return payload
