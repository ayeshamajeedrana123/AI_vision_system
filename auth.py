import bcrypt
from fastapi import Request

from database import SessionLocal, User


def verify_user(username: str, password: str):
    """
    Checks username/password against the database.
    Returns the User object if valid, otherwise None.
    """
    db = SessionLocal()
    user = db.query(User).filter(User.username == username).first()
    db.close()

    if not user:
        return None

    if bcrypt.checkpw(password.encode(), user.password_hash.encode()):
        return user

    return None


def is_logged_in(request: Request) -> bool:
    return request.session.get("user") is not None


def current_role(request: Request):
    return request.session.get("role")


def require_role(request: Request, allowed_roles: list) -> bool:
    """
    Returns True if the logged-in user's role is in allowed_roles.
    """
    role = request.session.get("role")
    return role in allowed_roles