import os
from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from app.database import connect

ALGORITHM = "HS256"
TOKEN_LIFETIME = timedelta(days=7)
bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password):
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password, password_hash):
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def create_token(user):
    secret = os.getenv("JWT_SECRET")
    if not secret:
        raise RuntimeError("JWT_SECRET is required.")
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": str(user["id"]),
            "name": user["name"],
            "email": user["email"],
            "role": user["role"],
            "iat": now,
            "exp": now + TOKEN_LIFETIME,
        },
        secret,
        algorithm=ALGORITHM,
    )


def authenticate(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)):
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Authentication required.")
    secret = os.getenv("JWT_SECRET")
    if not secret:
        raise RuntimeError("JWT_SECRET is required.")
    try:
        payload = jwt.decode(credentials.credentials, secret, algorithms=[ALGORITHM])
        if not payload.get("sub") or payload.get("role") not in ("agent", "customer"):
            raise HTTPException(status_code=401, detail="Invalid or expired token.")
        return {
            "id": payload["sub"],
            "name": payload.get("name", ""),
            "email": payload.get("email", ""),
            "role": payload["role"],
        }
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token.")


def require_agent(user=Depends(authenticate)):
    if user["role"] != "agent":
        raise HTTPException(status_code=403, detail="Agent access is required.")
    return user


def current_user_from_token(token):
    secret = os.getenv("JWT_SECRET")
    if not secret:
        raise RuntimeError("JWT_SECRET is required.")
    try:
        payload = jwt.decode(token, secret, algorithms=[ALGORITHM])
    except JWTError as error:
        raise ValueError("Invalid token") from error
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT id, name, email, role FROM users WHERE id = %s",
                (payload["sub"],),
            )
            return cursor.fetchone()
