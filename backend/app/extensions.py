"""API rate limiting (limit no. 1 in section 6 of the report).

- The key is the authenticated USER (token identifier), falling back to the IP address,
  so a school sharing one IP is not blocked all at once.
- The limit is read from configuration on each request (RATE_LIMIT_DEFAULT).
- Storage uses Redis when REDIS_URL is set. If Redis is unavailable, rate limiting is
  suspended instead of blocking the entire API.

Login attempts are handled by Better Auth on the frontend (auth.ts).
"""

from flask import current_app, g, jsonify
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address


def rate_limit_key():
    user = g.get("current_user")
    if user and user.get("id"):
        return f"user:{user['id']}"
    return get_remote_address()


def _limit(config_name):
    return lambda: current_app.config[config_name]


limiter = Limiter(
    key_func=rate_limit_key,
    default_limits=[_limit("RATE_LIMIT_DEFAULT")],
)

# Stricter limits for sensitive routes (file uploads and CSV imports)
limit_uploads = limiter.limit(_limit("RATE_LIMIT_UPLOADS"))
limit_imports = limiter.limit(_limit("RATE_LIMIT_IMPORTS"))


def rate_limit_exceeded(_error):
    response = jsonify(
        {"success": False, "error": "Trop de requetes, reessayez dans un instant"}
    )
    response.status_code = 429
    return response
