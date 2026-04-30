"""
Flask extensions — instantiated here, initialized in create_app().

Import from this module wherever you need db, jwt, etc.
"""

from flask_bcrypt import Bcrypt
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_marshmallow import Marshmallow
from flask_migrate import Migrate
from flask_smorest import Api
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
bcrypt = Bcrypt()
ma = Marshmallow()
cors = CORS()
api = Api()

# Phase 3 — per-IP rate limiter for the public triage endpoints. Default
# limits are intentionally generous so legitimate users hit the per-route
# `@limiter.limit(...)` ceilings before the global ones.
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["1000 per day", "120 per hour"],
)
