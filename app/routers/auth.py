"""Auth routes: Google sign-in, dev sign-in, and current-user lookup."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import accounts
from app.config import settings
from app.db import get_db
from app.models import User
from app.schemas import (
    AuthResponse,
    DevLoginRequest,
    GoogleAccessTokenRequest,
    GoogleLoginRequest,
    MeResponse,
    PasswordLoginRequest,
    RegisterRequest,
    UserOut,
)
from app.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_google_access_token,
    verify_google_id_token,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _auth_response(db: Session, user: User) -> dict:
    sub = accounts.ensure_subscription(db, user)
    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer",
        "user": accounts.serialize_user(user),
        "subscription": accounts.serialize_subscription(sub),
    }


@router.post("/google", response_model=AuthResponse)
def google_login(req: GoogleLoginRequest, db: Session = Depends(get_db)) -> dict:
    claims = verify_google_id_token(req.credential)
    if str(claims.get("email_verified", "")).lower() not in ("true", "1"):
        raise HTTPException(status_code=401, detail="Google email is not verified.")
    user = accounts.provision_user(
        db,
        email=claims["email"],
        name=claims.get("name", ""),
        picture=claims.get("picture", ""),
        google_sub=claims.get("sub"),
    )
    return _auth_response(db, user)


@router.post("/google/access-token", response_model=AuthResponse)
def google_access_login(req: GoogleAccessTokenRequest, db: Session = Depends(get_db)) -> dict:
    """Sign in with a Google OAuth access token obtained from the popup flow."""
    claims = verify_google_access_token(req.access_token)
    if str(claims.get("email_verified", "")).lower() not in ("true", "1"):
        raise HTTPException(status_code=401, detail="Google email is not verified.")
    user = accounts.provision_user(
        db,
        email=claims["email"],
        name=claims.get("name", ""),
        picture=claims.get("picture", ""),
        google_sub=claims.get("sub") or claims.get("user_id"),
    )
    return _auth_response(db, user)


@router.post("/register", response_model=AuthResponse)
def register(req: RegisterRequest, db: Session = Depends(get_db)) -> dict:
    """Create an email/password account."""
    existing = db.query(User).filter(User.email == req.email).first()
    if existing is not None:
        if existing.password_hash:
            raise HTTPException(
                status_code=409,
                detail="An account with this email already exists. Sign in instead.",
            )
        raise HTTPException(
            status_code=409,
            detail="This email is already registered with Google. Continue with Google.",
        )
    user = accounts.provision_user(
        db,
        email=req.email,
        name=(req.name or "").strip(),
        password_hash=hash_password(req.password),
    )
    return _auth_response(db, user)


@router.post("/login", response_model=AuthResponse)
def password_login(req: PasswordLoginRequest, db: Session = Depends(get_db)) -> dict:
    """Sign in with email + password."""
    user = db.query(User).filter(User.email == req.email).first()
    if user is None or not user.password_hash or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="This account is disabled.")
    return _auth_response(db, user)


@router.post("/dev-login", response_model=AuthResponse)
def dev_login(req: DevLoginRequest, db: Session = Depends(get_db)) -> dict:
    if not settings.dev_mode:
        raise HTTPException(status_code=403, detail="Dev login is disabled.")
    email = (req.email or "owner@demo.test").strip().lower()
    user = accounts.provision_user(db, email=email, name=req.name or email.split("@")[0])
    return _auth_response(db, user)


@router.get("/me", response_model=MeResponse)
def me(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    sub = accounts.ensure_subscription(db, user)
    return {
        "user": accounts.serialize_user(user),
        "subscription": accounts.serialize_subscription(sub),
    }


@router.get("/config")
def auth_config() -> dict:
    """Public hints the frontend uses to render the right login buttons."""
    return {
        "google_client_id": settings.google_client_id,
        "dev_mode": settings.dev_mode,
    }
