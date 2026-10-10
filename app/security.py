"""Authentication + authorization: Google ID-token verification, app JWTs, plan gates."""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone

import jwt
import requests
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.catalog import plan_features
from app.config import settings
from app.db import get_db
from app.models import Subscription, User

_bearer = HTTPBearer(auto_error=False)
_GOOGLE_TOKENINFO = "https://oauth2.googleapis.com/tokeninfo"
_PBKDF2_ITERATIONS = 200_000


# --- Email/password hashing (stdlib PBKDF2-HMAC-SHA256) ----------------------
def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PBKDF2_ITERATIONS)
    return "pbkdf2_sha256${}${}${}".format(
        _PBKDF2_ITERATIONS,
        base64.b64encode(salt).decode(),
        base64.b64encode(dk).decode(),
    )


def verify_password(password: str, stored: str) -> bool:
    if not stored:
        return False
    try:
        algo, iterations, salt_b64, hash_b64 = stored.split("$")
        if algo != "pbkdf2_sha256":
            return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(hash_b64)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(iterations))
        return hmac.compare_digest(dk, expected)
    except (ValueError, TypeError):
        return False


# --- App session tokens ------------------------------------------------------
def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(days=settings.jwt_expire_days)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> int:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        return int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


# --- Google ID token ---------------------------------------------------------
def verify_google_id_token(id_token: str) -> dict:
    """Validate a Google ID token via Google's tokeninfo endpoint."""
    if not settings.google_client_id:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google login is not configured. Set GOOGLE_CLIENT_ID, or use dev login.",
        )
    try:
        resp = requests.get(_GOOGLE_TOKENINFO, params={"id_token": id_token}, timeout=10)
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"Could not reach Google: {exc}") from exc
    if resp.status_code != 200:
        raise HTTPException(status_code=401, detail="Google rejected the sign-in token.")
    data = resp.json()
    if data.get("aud") != settings.google_client_id:
        raise HTTPException(status_code=401, detail="Token audience mismatch.")
    if not data.get("email"):
        raise HTTPException(status_code=401, detail="Google account has no email.")
    return data


def verify_google_access_token(access_token: str) -> dict:
    """Validate a Google OAuth access token (popup flow) via tokeninfo."""
    if not settings.google_client_id:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google login is not configured. Set GOOGLE_CLIENT_ID, or use dev login.",
        )
    try:
        resp = requests.get(_GOOGLE_TOKENINFO, params={"access_token": access_token}, timeout=10)
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"Could not reach Google: {exc}") from exc
    if resp.status_code != 200:
        raise HTTPException(status_code=401, detail="Google rejected the sign-in token.")
    data = resp.json()
    if data.get("aud") != settings.google_client_id:
        raise HTTPException(status_code=401, detail="Token audience mismatch.")
    if not data.get("email"):
        raise HTTPException(status_code=401, detail="Google account has no email.")
    return data


# --- Dependencies ------------------------------------------------------------
def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    if creds is None or not creds.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user_id = decode_access_token(creds.credentials)
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="Account not found or disabled.")
    return user


def get_subscription(db: Session, user: User) -> Subscription | None:
    return db.query(Subscription).filter(Subscription.user_id == user.id).first()


def require_active_plan(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    """Allow only users whose subscription is trialing or active."""
    sub = get_subscription(db, user)
    if sub is None or sub.status not in ("trialing", "active"):
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="An active subscription is required. Choose a plan to continue.",
        )
    if sub.status == "trialing" and sub.trial_end and sub.trial_end < datetime.utcnow():
        sub.status = "expired"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Your trial has ended. Choose a plan to continue.",
        )
    return user


def require_capability(capability: str):
    """Build a dependency that requires a specific plan capability."""

    def _dep(
        user: User = Depends(require_active_plan),
        db: Session = Depends(get_db),
    ) -> User:
        sub = get_subscription(db, user)
        feats = plan_features(sub.plan, sub.status)
        if not feats["capabilities"].get(capability, False):
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail=(
                    f"Your plan does not include {capability.replace('_', ' ')}. "
                    "Upgrade to unlock it."
                ),
            )
        return user

    return _dep
