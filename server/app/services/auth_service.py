"""Auth service — registration, authentication, token generation."""

from flask import current_app
from flask_jwt_extended import create_access_token, create_refresh_token

from app.extensions import bcrypt, db
from app.models.user import User


def register_user(email, password, first_name, last_name, role, hospital_id=None):
    """Register a new user. Returns the created User."""
    if User.query.filter_by(email=email).first():
        return None, "Email already registered"

    if hospital_id is None:
        hospital_id = current_app.config["DEFAULT_HOSPITAL_ID"]

    user = User(
        email=email,
        password_hash=bcrypt.generate_password_hash(password).decode("utf-8"),
        first_name=first_name,
        last_name=last_name,
        role=role,
        hospital_id=hospital_id,
    )
    db.session.add(user)
    db.session.commit()
    return user, None


def authenticate_user(email, password):
    """Verify credentials. Returns User or None."""
    user = User.query.filter_by(email=email, is_active=True).first()
    if user and bcrypt.check_password_hash(user.password_hash, password):
        return user
    return None


def generate_tokens(user):
    """Create access + refresh tokens with role and hospital_id claims."""
    additional_claims = {
        "role": user.role,
        "hospital_id": user.hospital_id,
        "email": user.email,
    }
    access_token = create_access_token(
        identity=str(user.id), additional_claims=additional_claims
    )
    refresh_token = create_refresh_token(
        identity=str(user.id), additional_claims=additional_claims
    )
    return access_token, refresh_token
