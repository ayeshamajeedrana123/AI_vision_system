import os
import bcrypt
from dotenv import load_dotenv
from fastapi import Request

load_dotenv()

APP_USERNAME = os.getenv("APP_USERNAME")
APP_PASSWORD_HASH = os.getenv("APP_PASSWORD_HASH")


def verify_user(username: str, password: str) -> bool:
    if username != APP_USERNAME:
        return False
    return bcrypt.checkpw(password.encode(), APP_PASSWORD_HASH.encode())


def is_logged_in(request: Request) -> bool:
    return request.session.get("user") is not None