"""Auth routes — register, login, me, refresh."""

from flask.views import MethodView
from flask_jwt_extended import get_jwt, get_jwt_identity, jwt_required
from flask_smorest import Blueprint, abort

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
