"""
Auth middleware — role_required() decorator.

Combines JWT verification, role checking, and tenant context injection.
Usage: @role_required("admin", "doctor")
"""

from functools import wraps

from flask import abort, g
from flask_jwt_extended import get_jwt, get_jwt_identity, verify_jwt_in_request


def role_required(*allowed_roles):
    """Decorator that requires JWT auth and checks role.

    Injects into flask.g:
        - g.current_user_id (int)
        - g.current_role (str)
        - g.hospital_id (int)
    """

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            role = claims.get("role")
            # super_admin bypasses all role checks
            if role != "super_admin" and role not in allowed_roles:
                abort(403, description="Insufficient permissions")
            g.current_user_id = int(get_jwt_identity())
            g.current_role = role
            g.hospital_id = claims.get("hospital_id")
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def inject_user_context():
    """Decorator that injects user context from JWT without role checking.

    Use for endpoints that any authenticated user can access.
    """

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            g.current_user_id = int(get_jwt_identity())
            g.current_role = claims.get("role")
            g.hospital_id = claims.get("hospital_id")
            return fn(*args, **kwargs)

        return wrapper

    return decorator
