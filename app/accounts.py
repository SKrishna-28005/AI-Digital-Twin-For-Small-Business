"""Account provisioning + response serializers."""
from __future__ import annotations

from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.catalog import PLANS, SEED_BUSINESSES, plan_features
from app.config import settings
from app.models import Business, Subscription, User


def get_owned_business(db: Session, user: User, store_id: str) -> Business:
    """Fetch a business belonging to ``user`` or raise 404. Enforces tenancy."""
    biz = (
        db.query(Business)
        .filter(Business.owner_id == user.id, Business.store_id == store_id)
        .first()
    )
    if biz is None:
        raise HTTPException(status_code=404, detail=f"Business not found: {store_id}")
    return biz


def serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "picture": user.picture,
        "is_admin": user.is_admin,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


def serialize_subscription(sub: Subscription | None) -> dict | None:
    if sub is None:
        return None
    feats = plan_features(sub.plan, sub.status)
    return {
        "plan": sub.plan,
        "status": sub.status,
        "price_cents": sub.price_cents,
        "trial_end": sub.trial_end.isoformat() if sub.trial_end else None,
        "current_period_end": sub.current_period_end.isoformat() if sub.current_period_end else None,
        "canceled_at": sub.canceled_at.isoformat() if sub.canceled_at else None,
        "features": feats,
    }


def ensure_subscription(db: Session, user: User) -> Subscription:
    sub = db.query(Subscription).filter(Subscription.user_id == user.id).first()
    if sub is not None:
        return sub
    plan = settings.trial_plan
    now = datetime.utcnow()
    end = now + timedelta(days=settings.trial_days)
    sub = Subscription(
        user_id=user.id,
        plan=plan,
        status="trialing",
        price_cents=PLANS.get(plan, {}).get("price_cents", 0),
        trial_end=end,
        current_period_end=end,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return sub


def seed_businesses(db: Session, user: User) -> None:
    """Give a brand-new account a few starter businesses so the app is usable at once."""
    existing = db.query(Business).filter(Business.owner_id == user.id).count()
    if existing:
        return
    for seed in SEED_BUSINESSES:
        db.add(Business(owner_id=user.id, **seed))
    db.commit()


def provision_user(
    db: Session,
    *,
    email: str,
    name: str = "",
    picture: str = "",
    google_sub: str | None = None,
    password_hash: str | None = None,
) -> User:
    """Find-or-create a user and make sure they have a subscription + starter data."""
    email = email.strip().lower()
    user: User | None = None
    if google_sub:
        user = db.query(User).filter(User.google_sub == google_sub).first()
    if user is None:
        user = db.query(User).filter(User.email == email).first()
    if user is None:
        user = User(
            email=email,
            name=name or email.split("@")[0],
            picture=picture,
            google_sub=google_sub,
            password_hash=password_hash or "",
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    else:
        # Refresh profile fields coming from Google.
        if google_sub and not user.google_sub:
            user.google_sub = google_sub
        if password_hash and not user.password_hash:
            user.password_hash = password_hash
        if name:
            user.name = name
        if picture:
            user.picture = picture
        db.commit()

    ensure_subscription(db, user)
    seed_businesses(db, user)
    return user
