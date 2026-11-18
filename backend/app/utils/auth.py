"""
Authentication utilities for JWT token verification
"""

import os
import requests
from functools import wraps
from flask import request, jsonify
import jwt
from jwt.exceptions import InvalidTokenError
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives import serialization
import base64
from typing import Dict, Optional, Any
import time

BETTER_AUTH_URL = os.getenv("BETTER_AUTH_URL", "http://localhost:3000")
BETTER_AUTH_INTERNAL_URL = os.getenv("BETTER_AUTH_INTERNAL_URL", BETTER_AUTH_URL)
JWKS_URL = f"{BETTER_AUTH_INTERNAL_URL.rstrip('/')}/api/auth/jwks"

_jwks_cache: Optional[Dict[str, Any]] = None
_jwks_cached_at: float = 0.0
JWKS_TTL_SECONDS = 300  # 5 minutes


def get_jwks() -> Dict[str, Any]:
    """
    Fetch JWKS (JSON Web Key Set) from Better Auth
    Caches the result as JWKS doesn't change frequently
    """
    global _jwks_cache, _jwks_cached_at

    if _jwks_cache is not None and (time.time() - _jwks_cached_at) < JWKS_TTL_SECONDS:
        return _jwks_cache

    try:
        print(f"[AUTH DEBUG] Fetching JWKS from: {JWKS_URL}")
        response = requests.get(JWKS_URL, timeout=5)
        response.raise_for_status()
        _jwks_cache = response.json()
        _jwks_cached_at = time.time()
        print(
            f"[AUTH DEBUG] JWKS fetched successfully. Keys: {len(_jwks_cache.get('keys', []))}"
        )
        return _jwks_cache
    except requests.RequestException as e:
        print(f"[AUTH DEBUG] Error fetching JWKS from {JWKS_URL}: {e}")
        print(
            f"[AUTH DEBUG] Make sure the frontend (Better Auth) is running on {BETTER_AUTH_URL}"
        )
        raise Exception(
            f"Failed to fetch JWKS from Better Auth at {JWKS_URL}. Is the frontend running?"
        )


def get_public_key(token: str):
    """
    Extract the public key from JWKS based on the kid (key ID) in the token header
    Returns an ed25519 public key object for EdDSA verification
    """
    try:
        # Get unverified header to find the kid
        headers = jwt.get_unverified_header(token)
        kid = headers.get("kid")
        alg = headers.get("alg")

        print(f"[AUTH DEBUG] Token algorithm: {alg}, kid: {kid}")

        if not kid:
            raise ValueError("Token missing 'kid' in header")

        jwks = get_jwks()

        # Find the matching key
        for key in jwks.get("keys", []):
            if key.get("kid") == kid:
                print(f"[AUTH DEBUG] Found matching key for kid: {kid}")

                # Handle EdDSA (Ed25519) keys
                if key.get("kty") == "OKP" and key.get("crv") == "Ed25519":
                    # Decode the x coordinate (public key)
                    x = key.get("x")
                    if not x:
                        raise ValueError("EdDSA key missing 'x' parameter")

                    # Decode base64url to bytes
                    public_key_bytes = base64.urlsafe_b64decode(x + "==")  # Add padding

                    # Create Ed25519 public key
                    public_key = ed25519.Ed25519PublicKey.from_public_bytes(
                        public_key_bytes
                    )

                    # Convert to PEM format for PyJWT
                    pem = public_key.public_bytes(
                        encoding=serialization.Encoding.PEM,
                        format=serialization.PublicFormat.SubjectPublicKeyInfo,
                    )
                    print(f"[AUTH DEBUG] EdDSA public key created successfully")
                    return pem
                else:
                    # For other key types, return the JWK dict
                    return key

        # Key not found, clear cache and retry
        print(f"[AUTH DEBUG] Key not found for kid {kid}, clearing cache and retrying")
        global _jwks_cache
        _jwks_cache = None
        jwks = get_jwks()

        for key in jwks.get("keys", []):
            if key.get("kid") == kid:
                if key.get("kty") == "OKP" and key.get("crv") == "Ed25519":
                    x = key.get("x")
                    public_key_bytes = base64.urlsafe_b64decode(x + "==")
                    public_key = ed25519.Ed25519PublicKey.from_public_bytes(
                        public_key_bytes
                    )
                    pem = public_key.public_bytes(
                        encoding=serialization.Encoding.PEM,
                        format=serialization.PublicFormat.SubjectPublicKeyInfo,
                    )
                    return pem
                else:
                    return key

        raise ValueError(f"Public key not found for kid: {kid}")

    except Exception as e:
        print(f"[AUTH DEBUG] Error getting public key: {e}")
        import traceback

        traceback.print_exc()
        raise


def verify_jwt_token(token: str) -> Dict[str, Any]:
    """
    Verify and decode a JWT token using Better Auth's JWKS

    Args:
        token: The JWT token string

    Returns:
        The decoded token payload containing user information

    Raises:
        Exception: If token is invalid or verification fails
    """
    try:
        print(f"[AUTH DEBUG] Starting token verification...")
        print(f"[AUTH DEBUG] JWKS_URL: {JWKS_URL}")

        public_key = get_public_key(token)
        print(f"[AUTH DEBUG] Public key retrieved successfully")

        # Decode and verify the token
        payload = jwt.decode(
            token,
            public_key,
            algorithms=["EdDSA", "ES256", "RS256", "PS256"],
            issuer=BETTER_AUTH_URL,
            audience=BETTER_AUTH_URL,
            options={"verify_signature": True, "verify_exp": True},
        )

        print(f"[AUTH DEBUG] Token decoded successfully")
        return payload

    except InvalidTokenError as e:
        print(f"[AUTH DEBUG] JWT verification failed: {e}")
        raise Exception(f"Invalid token: {str(e)}")
    except Exception as e:
        print(f"[AUTH DEBUG] Token verification error: {e}")
        import traceback

        traceback.print_exc()
        raise


def get_current_user() -> Optional[Dict[str, Any]]:
    """
    Extract and verify the current user from the request's Authorization header

    Returns:
        User information from the JWT payload, or None if no valid token
    """
    auth_header = request.headers.get("Authorization")
   

    if not auth_header:
        print("[AUTH DEBUG] No Authorization header found")
        return None

    # Extract token from "Bearer <token>" format
    parts = auth_header.split()

    if len(parts) != 2 or parts[0].lower() != "bearer":
        print(f"[AUTH DEBUG] Invalid Authorization format. Parts count: {len(parts)}")
        return None

    token = parts[1]

    try:
        payload = verify_jwt_token(token)
        print(f"[AUTH DEBUG] Token verified successfully. User: {payload.get('email')}")
        return payload
    except Exception as e:
        print(f"[AUTH DEBUG] Failed to verify token: {e}")
        import traceback

        traceback.print_exc()
        return None


def require_auth(f):
    """
    Decorator to require authentication for a route
    Adds the current user to kwargs as 'current_user'
    """

    @wraps(f)
    def decorated_function(*args, **kwargs):
        current_user = get_current_user()

        if not current_user:
            return jsonify({"success": False, "error": "Authentication required"}), 401

        kwargs["current_user"] = current_user
        return f(*args, **kwargs)

    return decorated_function


def require_role(*allowed_roles):
    """
    Decorator to require specific roles for a route
    Usage: @require_role('teacher', 'admin')
    """

    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            current_user = get_current_user()

            if not current_user:
                return (
                    jsonify({"success": False, "error": "Authentication required"}),
                    401,
                )

            user_role = current_user.get("role")

            if user_role not in allowed_roles:
                return (
                    jsonify(
                        {
                            "success": False,
                            "error": f"Access denied. Required roles: {', '.join(allowed_roles)}",
                        }
                    ),
                    403,
                )

            kwargs["current_user"] = current_user
            return f(*args, **kwargs)

        return decorated_function

    return decorator
