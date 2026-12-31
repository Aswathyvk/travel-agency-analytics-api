"""All settings in one place. Each can be changed by an environment variable."""
import os

from dotenv import load_dotenv

load_dotenv()  # reads the .env file, if there is one

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./travel.db")
SECRET_KEY = os.getenv("SECRET_KEY", "")
if len(SECRET_KEY) < 32:
    raise RuntimeError("SECRET_KEY is missing or short. Put it in .env (see README).")
TOKEN_MINUTES = int(os.getenv("TOKEN_MINUTES", "60"))
MAX_CSV_MB = int(os.getenv("MAX_CSV_MB", "5"))
MAX_CSV_BYTES = MAX_CSV_MB * 1024 * 1024
