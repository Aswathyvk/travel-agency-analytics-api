from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import SECRET_KEY, TOKEN_MINUTES
from app.database import get_db
from app.models import User

# Set SECRET_KEY on a real server. Without it, a restart logs everyone out.
ALGORITHM = "HS256"

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


class UserIn(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8)

    @field_validator("password")
    @classmethod
    def not_too_long(cls, value):
        if len(value.encode()) > 72:  # bcrypt limit
            raise ValueError("Password is too long")
        rules = [str.isupper, str.islower, str.isdigit, lambda c: not c.isalnum() and not c.isspace()]
        if not all(any(rule(c) for c in value) for rule in rules):
            raise ValueError("Password needs a capital, a small letter, a number and a symbol")
        return value


@router.post("/register", status_code=201)
def register(data: UserIn, db: Session = Depends(get_db)):
    hashed = bcrypt.hashpw(data.password.encode(), bcrypt.gensalt()).decode()
    db.add(User(username=data.username, password_hash=hashed))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Username already exists")
    return {"username": data.username}


@router.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == form.username))
    password = form.password.encode()
    if not user or len(password) > 72 or not bcrypt.checkpw(password, user.password_hash.encode()):
        raise HTTPException(401, "Wrong username or password")
    expires = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_MINUTES)
    token = jwt.encode({"sub": user.username, "exp": expires}, SECRET_KEY, algorithm=ALGORITHM)
    return {"access_token": token, "token_type": "bearer"}


def current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    error = HTTPException(401, "Please log in", headers={"WWW-Authenticate": "Bearer"})
    try:
        username = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])["sub"]
    except (jwt.InvalidTokenError, KeyError):
        raise error
    user = db.scalar(select(User).where(User.username == username))
    if user is None:
        raise error
    return user