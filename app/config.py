import certifi
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Application configuration loaded from environment variables."""

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-fallback")

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "mysql+pymysql://root:auction1234@127.0.0.1:3306/auction_db",
    )
    SQLALCHEMY_ENGINE_OPTIONS = {
    "connect_args": {"ssl": {"ca": certifi.where()}, "connect_timeout": 10},
    "pool_pre_ping": True,
}

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "connect_args": {
            "ssl": {
                "ssl_verify_cert": True,
                "ssl_verify_identity": True,
            }
        },
    }
