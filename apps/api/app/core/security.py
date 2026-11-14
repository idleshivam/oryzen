import base64
import hashlib
import hmac
import json
import os
import time
from datetime import datetime, timedelta, timezone
from typing import Any

from app.core.config import ALGORITHM, SECRET_KEY

try:
    import bcrypt  # type: ignore
    HAS_BCRYPT = True
except ImportError:
    HAS_BCRYPT = False

try:
    import jwt  # type: ignore
    HAS_PYJWT = True
except ImportError:
    HAS_PYJWT = False


def hash_password(password: str) -> str:
    """Hashes a plaintext password using bcrypt or pbkdf2_sha256."""
    if HAS_BCRYPT:
        pwd_bytes = password.encode("utf-8")
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(pwd_bytes, salt).decode("utf-8")
    
    # Secure fallback: PBKDF2-HMAC-SHA256
    salt = os.urandom(16)
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
    return f"pbkdf2:sha256:100000${salt.hex()}${key.hex()}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plaintext password against the stored hash."""
    if not hashed_password:
        return False

    if hashed_password.startswith("$2b$") or hashed_password.startswith("$2a$"):
        if HAS_BCRYPT:
            return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
        return False

    if hashed_password.startswith("pbkdf2:"):
        try:
            parts = hashed_password.split("$")
            salt = bytes.fromhex(parts[1])
            expected_key = bytes.fromhex(parts[2])
            computed_key = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), salt, 100000)
            return hmac.compare_digest(expected_key, computed_key)
        except Exception:
            return False

    return False


def create_access_token(data: dict[str, Any], expires_delta: timedelta | None = None) -> str:
    """Creates a signed JWT token."""
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(hours=24)

    to_encode.update({"exp": int(expire.timestamp()), "iat": int(now.timestamp())})

    if HAS_PYJWT:
        return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

    # Built-in HS256 JWT encoder fallback
    def b64url(b: bytes) -> str:
        return base64.urlsafe_b64encode(b).rstrip(b"=").decode("ascii")

    header = json.dumps({"typ": "JWT", "alg": "HS256"}).encode("utf-8")
    payload = json.dumps(to_encode).encode("utf-8")
    unsigned_token = f"{b64url(header)}.{b64url(payload)}"
    sig = hmac.new(SECRET_KEY.encode("utf-8"), unsigned_token.encode("utf-8"), hashlib.sha256).digest()
    return f"{unsigned_token}.{b64url(sig)}"


def decode_access_token(token: str) -> dict[str, Any] | None:
    """Decodes and validates a signed JWT token."""
    if HAS_PYJWT:
        try:
            return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        except Exception:
            return None

    # Built-in HS256 JWT decoder fallback
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        header_b64, payload_b64, sig_b64 = parts

        unsigned_token = f"{header_b64}.{payload_b64}"
        expected_sig = hmac.new(
            SECRET_KEY.encode("utf-8"),
            unsigned_token.encode("utf-8"),
            hashlib.sha256
        ).digest()

        # Add padding back if necessary
        pad = len(sig_b64) % 4
        if pad:
            sig_b64 += "=" * (4 - pad)
        given_sig = base64.urlsafe_b64decode(sig_b64.encode("ascii"))

        if not hmac.compare_digest(expected_sig, given_sig):
            return None

        pad_payload = len(payload_b64) % 4
        if pad_payload:
            payload_b64 += "=" * (4 - pad_payload)
        payload_data = json.loads(base64.urlsafe_b64decode(payload_b64.encode("ascii")).decode("utf-8"))

        if "exp" in payload_data and payload_data["exp"] < time.time():
            return None

        return payload_data
    except Exception:
        return None

