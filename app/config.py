"""All settings in one place. Each can be changed by an environment variable."""
import os
import secrets

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./travel.db")
SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
TOKEN_MINUTES = int(os.getenv("TOKEN_MINUTES", "60"))
MAX_CSV_MB = int(os.getenv("MAX_CSV_MB", "5"))
MAX_CSV_BYTES = MAX_CSV_MB * 1024 * 1024
