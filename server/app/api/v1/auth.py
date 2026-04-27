"""Auth routes — register, login, me, refresh, avatar upload."""

import os
import uuid

from flask import current_app, request
from flask.views import MethodView
from flask_jwt_extended import get_jwt, get_jwt_identity, jwt_required
from flask_smorest import Blueprint, abort
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models.user import User
from app.schemas.auth import (
    AuthResponseSchema,
    LoginSchema,
    RegisterSchema,
    TokenSchema,
    UserSchema,
)
from app.services.auth_service import (
    authenticate_user,
    generate_tokens,
    register_user,
)

blp = Blueprint("auth", __name__, description="Authentication")


@blp.route("/register")
class Register(MethodView):
    @blp.arguments(RegisterSchema)
    @blp.response(201, AuthResponseSchema)
    def post(self, data):
        """Register a new user."""
        user, error = register_user(
            email=data["email"],
            password=data["password"],
            first_name=data["first_name"],
            last_name=data["last_name"],
            role=data["role"],
        )
        if error:
            abort(409, message=error)

        access_token, refresh_token = generate_tokens(user)
        return {
            "user": user,
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
        }


@blp.route("/login")
class Login(MethodView):
    @blp.arguments(LoginSchema)
    @blp.response(200, TokenSchema)
    def post(self, data):
        """Login with email and password."""
        user = authenticate_user(data["email"], data["password"])
        if not user:
            abort(401, message="Invalid email or password")

        access_token, refresh_token = generate_tokens(user)
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
        }


@blp.route("/me")
class CurrentUser(MethodView):
    @jwt_required()
    @blp.response(200, UserSchema)
    def get(self):
        """Get current authenticated user."""
        user_id = int(get_jwt_identity())
        user = User.query.get_or_404(user_id)
        return user


@blp.route("/refresh")
class RefreshToken(MethodView):
    @jwt_required(refresh=True)
    @blp.response(200, TokenSchema)
    def post(self):
        """Refresh the access token."""
        user_id = get_jwt_identity()
        claims = get_jwt()
        from flask_jwt_extended import create_access_token

        access_token = create_access_token(
            identity=user_id,
            additional_claims={
                "role": claims.get("role"),
                "hospital_id": claims.get("hospital_id"),
                "email": claims.get("email"),
            },
        )
        return {"access_token": access_token, "token_type": "bearer"}


@blp.route("/avatar")
class AvatarUpload(MethodView):
    @jwt_required()
    @blp.response(200, UserSchema)
    def post(self):
        """Upload a profile photo."""
        user_id = int(get_jwt_identity())
        user = User.query.get_or_404(user_id)

        if "file" not in request.files:
            abort(400, message="No file provided")

        file = request.files["file"]
        if not file.filename:
            abort(400, message="No file selected")

        # Validate extension
        ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
        allowed = current_app.config.get("ALLOWED_AVATAR_EXTENSIONS", {"jpg", "jpeg", "png", "webp"})
        if ext not in allowed:
            abort(400, message=f"File type not allowed. Use: {', '.join(allowed)}")

        # Validate size
        file.seek(0, os.SEEK_END)
        size = file.tell()
        file.seek(0)
        max_size = current_app.config.get("MAX_AVATAR_SIZE", 2 * 1024 * 1024)
        if size > max_size:
            abort(400, message="File too large. Maximum 2MB.")

        # Save file
        upload_dir = os.path.join(
            current_app.config.get("UPLOAD_FOLDER", "uploads"), "avatars"
        )
        os.makedirs(upload_dir, exist_ok=True)

        filename = f"{user_id}_{uuid.uuid4().hex[:8]}.{ext}"
        filepath = os.path.join(upload_dir, secure_filename(filename))
        file.save(filepath)

        # Update user
        user.avatar_url = f"/uploads/avatars/{filename}"
        db.session.commit()
        return user
