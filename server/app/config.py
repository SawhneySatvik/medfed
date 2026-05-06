import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()


class BaseConfig:
    """Base configuration shared across all environments."""

    # Flask
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-me-in-production")

    # SQLAlchemy
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # JWT
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", os.getenv("SECRET_KEY", "dev-jwt-secret"))
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30))
    )
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(
        days=int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", 7))
    )

    # flask-smorest / OpenAPI
    API_TITLE = "MedFlow HMS API"
    API_VERSION = "v1"
    OPENAPI_VERSION = "3.0.3"
    OPENAPI_URL_PREFIX = "/"
    OPENAPI_SWAGGER_UI_PATH = "/docs"
    OPENAPI_SWAGGER_UI_URL = "https://cdn.jsdelivr.net/npm/swagger-ui-dist/"

    # CORS
    ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")

    # File uploads
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads")
    MAX_AVATAR_SIZE = 2 * 1024 * 1024  # 2MB
    ALLOWED_AVATAR_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}

    # Multi-tenancy
    DEFAULT_HOSPITAL_ID = int(os.getenv("DEFAULT_HOSPITAL_ID", 1))

    # Feature flags
    FEATURE_FLAGS = {
        "ai_triage": os.getenv("AI_MODE", "mock") == "live",
        # Phase 3.5 — doctor-facing clinical AI (SOAP summary, ICD-10
        # suggest, drug interactions, discharge summary). Independent
        # of `ai_triage` so operators can ship one without the other.
        "ai_clinical": os.getenv("AI_MODE", "mock") == "live"
        or os.getenv("ENABLE_AI_CLINICAL", "true").lower() in {"1", "true", "yes"},
        "federated_learning": True,
        "firebase_notifications": False,
        "redis_cache": False,
        "insurance_module": False,
        "pharmacy_module": False,
    }

    # Phase 3 — Triage chatbot config
    AI_MODE = os.getenv("AI_MODE", "mock")  # "live" or "mock"
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    MAX_TRIAGE_TURNS = int(os.getenv("MAX_TRIAGE_TURNS", 10))
    TRIAGE_RATE_LIMIT = os.getenv(
        "TRIAGE_RATE_LIMIT", "10 per minute, 100 per day"
    )
    GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "")


class DevConfig(BaseConfig):
    """Development configuration — SQLite, debug on."""

    DEBUG = True
    ENVIRONMENT = "dev"
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///medflow_dev.db")


class TestConfig(BaseConfig):
    """Testing configuration — in-memory SQLite."""

    TESTING = True
    ENVIRONMENT = "test"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    JWT_SECRET_KEY = "test-secret-key"
    # Force mock mode in tests — no live Gemini calls under any
    # circumstance; flask-limiter is also disabled so per-route caps
    # don't interfere with deterministic test runs.
    AI_MODE = "mock"
    RATELIMIT_ENABLED = False


class ProdConfig(BaseConfig):
    """Production configuration — PostgreSQL, debug off."""

    DEBUG = False
    ENVIRONMENT = "prod"
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")


config_map = {
    "dev": DevConfig,
    "test": TestConfig,
    "prod": ProdConfig,
}
