"""Comprehensive admin router: users, subscriptions, businesses, payment config."""
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Business, Invoice, PaymentMethod, Subscription, User
from app.security import get_current_user

router = APIRouter(prefix="/api/admin", tags=["admin"])


# ---------------------------------------------------------------------------
# Security
# ---------------------------------------------------------------------------

def _require_admin(user: User) -> None:
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required.")


# ---------------------------------------------------------------------------
# Dashboard KPIs
# ---------------------------------------------------------------------------

@router.get("/dashboard")
def get_admin_dashboard(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> dict:
    _require_admin(user)

    total_users = db.query(User).count()
    active_subs = db.query(Subscription).filter(Subscription.status == "active").count()

    paid_invoices = db.query(Invoice).filter(Invoice.status == "paid").all()
    mrr_cents = sum(inv.amount_cents for inv in paid_invoices)

    recent_users = db.query(User).order_by(User.id.desc()).limit(10).all()
    pending_invoices = (
        db.query(Invoice)
        .filter(Invoice.status == "pending")
        .order_by(Invoice.id.desc())
        .limit(10)
        .all()
    )

    return {
        "kpis": {
            "total_users": total_users,
            "active_subscriptions": active_subs,
            "mrr_cents": mrr_cents,
        },
        "recent_users": [
            {"id": u.id, "email": u.email, "name": u.name, "created_at": u.created_at.isoformat()}
            for u in recent_users
        ],
        "pending_invoices": [
            {
                "id": i.id,
                "user_id": i.user_id,
                "amount_cents": i.amount_cents,
                "status": i.status,
                "plan": i.plan,
                "number": i.number,
                "created_at": i.created_at.isoformat(),
            }
            for i in pending_invoices
        ],
    }


@router.post("/verify-invoice/{invoice_id}")
def admin_verify_invoice(
    invoice_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    _require_admin(user)

    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if inv.status != "pending":
        raise HTTPException(status_code=400, detail="Invoice is not pending")

    sub = db.query(Subscription).filter(Subscription.user_id == inv.user_id).first()
    if sub and sub.status == "pending":
        now = datetime.utcnow()
        sub.status = "active"
        sub.current_period_end = now + timedelta(days=30)
        inv.status = "paid"
        inv.period_end = sub.current_period_end
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------------------
# Global Settings (Keys & Plans)
# ---------------------------------------------------------------------------

import os
import re

class GlobalSettings(BaseModel):
    stripe_key: str | None = None
    payu_key: str | None = None
    starter_price_cents: int | None = None
    pro_price_cents: int | None = None
    business_price_cents: int | None = None

@router.get("/settings")
def get_global_settings(user: User = Depends(get_current_user)) -> dict:
    _require_admin(user)
    
    # Read .env for keys
    stripe_key = ""
    payu_key = ""
    if os.path.exists(".env"):
        with open(".env", "r") as f:
            content = f.read()
            if m := re.search(r"^STRIPE_SECRET_KEY=(.*)$", content, re.MULTILINE):
                stripe_key = m.group(1).strip()
            if m := re.search(r"^PAYU_KEY=(.*)$", content, re.MULTILINE):
                payu_key = m.group(1).strip()

    # Read catalog.py for prices
    from app.catalog import PLANS
    return {
        "stripe_key": stripe_key,
        "payu_key": payu_key,
        "starter_price_cents": PLANS["starter"]["price_cents"],
        "pro_price_cents": PLANS["pro"]["price_cents"],
        "business_price_cents": PLANS["business"]["price_cents"],
    }

@router.put("/settings")
def update_global_settings(req: GlobalSettings, user: User = Depends(get_current_user)) -> dict:
    _require_admin(user)
    
    # Update .env
    env_path = ".env"
    if not os.path.exists(env_path):
        open(env_path, "w").close()
        
    with open(env_path, "r") as f:
        env_content = f.read()
        
    if req.stripe_key is not None:
        if "STRIPE_SECRET_KEY=" in env_content:
            env_content = re.sub(r"^STRIPE_SECRET_KEY=.*$", f"STRIPE_SECRET_KEY={req.stripe_key}", env_content, flags=re.MULTILINE)
        else:
            env_content += f"\nSTRIPE_SECRET_KEY={req.stripe_key}"
            
    if req.payu_key is not None:
        if "PAYU_KEY=" in env_content:
            env_content = re.sub(r"^PAYU_KEY=.*$", f"PAYU_KEY={req.payu_key}", env_content, flags=re.MULTILINE)
        else:
            env_content += f"\nPAYU_KEY={req.payu_key}"
            
    with open(env_path, "w") as f:
        f.write(env_content.strip() + "\n")
        
    # Update catalog.py (crude but effective text replacement)
    cat_path = "app/catalog.py"
    if os.path.exists(cat_path):
        with open(cat_path, "r") as f:
            cat_content = f.read()
            
        if req.starter_price_cents is not None:
            # Need to find the block for "starter" and replace its price_cents
            # A simpler regex to replace the exact line
            cat_content = re.sub(r'("starter":\s*\{[^}]*?"price_cents":\s*)\d+', r'\g<1>' + str(req.starter_price_cents), cat_content, flags=re.DOTALL)
        if req.pro_price_cents is not None:
            cat_content = re.sub(r'("pro":\s*\{[^}]*?"price_cents":\s*)\d+', r'\g<1>' + str(req.pro_price_cents), cat_content, flags=re.DOTALL)
        if req.business_price_cents is not None:
            cat_content = re.sub(r'("business":\s*\{[^}]*?"price_cents":\s*)\d+', r'\g<1>' + str(req.business_price_cents), cat_content, flags=re.DOTALL)
            
        with open(cat_path, "w") as f:
            f.write(cat_content)

    # Also update in-memory PLANS so active requests see it immediately
    try:
        from app.catalog import PLANS
        if req.starter_price_cents is not None and "starter" in PLANS:
            PLANS["starter"]["price_cents"] = req.starter_price_cents
        if req.pro_price_cents is not None and "pro" in PLANS:
            PLANS["pro"]["price_cents"] = req.pro_price_cents
        if req.business_price_cents is not None and "business" in PLANS:
            PLANS["business"]["price_cents"] = req.business_price_cents
    except Exception:
        pass
            
    return {"ok": True}

# ---------------------------------------------------------------------------
# User Management
# ---------------------------------------------------------------------------

class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    is_admin: Optional[bool] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None


@router.get("/users")
def list_users(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[dict]:
    _require_admin(user)
    users = db.query(User).order_by(User.id.desc()).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "name": u.name,
            "is_admin": u.is_admin,
            "is_active": u.is_active,
            "created_at": u.created_at.isoformat(),
        }
        for u in users
    ]


@router.put("/users/{user_id}")
def update_user(
    user_id: int,
    req: UserUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    _require_admin(user)
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    if req.name is not None:
        target.name = req.name
    if req.email is not None:
        target.email = req.email
    if req.is_admin is not None:
        target.is_admin = req.is_admin
    if req.is_active is not None:
        target.is_active = req.is_active
    if req.password:
        from app.security import hash_password
        target.password_hash = hash_password(req.password)
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------------------
# Subscription / Billing Management
# ---------------------------------------------------------------------------

class SubscriptionUpdate(BaseModel):
    plan: Optional[str] = None
    status: Optional[str] = None
    price_cents: Optional[int] = None


class PaymentMethodUpdate(BaseModel):
    kind: Optional[str] = None
    brand: Optional[str] = None
    last4: Optional[str] = None
    holder: Optional[str] = None
    details: Optional[str] = None
    is_default: Optional[bool] = None


@router.get("/subscriptions")
def list_subscriptions(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[dict]:
    _require_admin(user)
    subs = (
        db.query(Subscription, User)
        .join(User, Subscription.user_id == User.id)
        .order_by(Subscription.id.desc())
        .all()
    )
    return [
        {
            "id": s.id,
            "user_id": s.user_id,
            "user_email": u.email,
            "user_name": u.name,
            "plan": s.plan,
            "status": s.status,
            "price_cents": s.price_cents,
            "trial_end": s.trial_end.isoformat() if s.trial_end else None,
            "current_period_end": s.current_period_end.isoformat() if s.current_period_end else None,
            "created_at": s.created_at.isoformat(),
        }
        for s, u in subs
    ]


@router.put("/subscriptions/{sub_id}")
def update_subscription(
    sub_id: int,
    req: SubscriptionUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    _require_admin(user)
    sub = db.query(Subscription).filter(Subscription.id == sub_id).first()
    if not sub:
        raise HTTPException(status_code=404, detail="Subscription not found")
    if req.plan is not None:
        sub.plan = req.plan
    if req.status is not None:
        sub.status = req.status
    if req.price_cents is not None:
        sub.price_cents = req.price_cents
    db.commit()
    return {"ok": True}


@router.get("/payment-methods")
def list_all_payment_methods(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[dict]:
    _require_admin(user)
    methods = (
        db.query(PaymentMethod, User)
        .join(User, PaymentMethod.user_id == User.id)
        .order_by(PaymentMethod.id.desc())
        .all()
    )
    return [
        {
            "id": pm.id,
            "user_id": pm.user_id,
            "user_email": u.email,
            "kind": pm.kind,
            "brand": pm.brand,
            "last4": pm.last4,
            "holder": pm.holder,
            "details": pm.details,
            "is_default": pm.is_default,
        }
        for pm, u in methods
    ]


@router.put("/payment-methods/{pm_id}")
def update_payment_method(
    pm_id: int,
    req: PaymentMethodUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    _require_admin(user)
    pm = db.query(PaymentMethod).filter(PaymentMethod.id == pm_id).first()
    if not pm:
        raise HTTPException(status_code=404, detail="Payment method not found")
    if req.kind is not None:
        pm.kind = req.kind
    if req.brand is not None:
        pm.brand = req.brand
    if req.last4 is not None:
        pm.last4 = req.last4
    if req.holder is not None:
        pm.holder = req.holder
    if req.details is not None:
        pm.details = req.details
    if req.is_default is not None:
        pm.is_default = req.is_default
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------------------
# Business Management (cross-tenant)
# ---------------------------------------------------------------------------

class BusinessCreate(BaseModel):
    owner_id: int
    name: str
    store_id: str
    business_type: str = "generic"
    region: str = ""
    base_price: float = 5.0
    base_marketing_spend: float = 100.0
    base_staff_count: int = 4


class BusinessUpdate(BaseModel):
    name: Optional[str] = None
    region: Optional[str] = None
    base_price: Optional[float] = None
    price_elasticity: Optional[float] = None
    base_marketing_spend: Optional[float] = None
    marketing_max_lift: Optional[float] = None
    marketing_k: Optional[float] = None
    base_staff_count: Optional[int] = None
    staff_productivity: Optional[float] = None
    wage_per_employee: Optional[float] = None
    fixed_costs: Optional[float] = None
    cogs_ratio: Optional[float] = None


@router.get("/businesses")
def list_all_businesses(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[dict]:
    _require_admin(user)
    rows = (
        db.query(Business, User)
        .join(User, Business.owner_id == User.id)
        .order_by(Business.id.desc())
        .all()
    )
    return [
        {
            "id": b.id,
            "store_id": b.store_id,
            "name": b.name,
            "owner_id": b.owner_id,
            "owner_email": u.email,
            "region": b.region,
            "business_type": b.business_type,
            "base_price": b.base_price,
            "base_marketing_spend": b.base_marketing_spend,
            "base_staff_count": b.base_staff_count,
            "created_at": b.created_at.isoformat(),
        }
        for b, u in rows
    ]


@router.post("/businesses")
def admin_create_business(
    req: BusinessCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    _require_admin(user)
    owner = db.query(User).filter(User.id == req.owner_id).first()
    if not owner:
        raise HTTPException(status_code=404, detail="Owner user not found")
    biz = Business(
        owner_id=req.owner_id,
        store_id=req.store_id,
        name=req.name,
        business_type=req.business_type,
        region=req.region,
        base_price=req.base_price,
        base_marketing_spend=req.base_marketing_spend,
        base_staff_count=req.base_staff_count,
    )
    db.add(biz)
    db.commit()
    db.refresh(biz)
    return {"ok": True, "id": biz.id}


@router.put("/businesses/{biz_id}")
def update_business(
    biz_id: int,
    req: BusinessUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    _require_admin(user)
    biz = db.query(Business).filter(Business.id == biz_id).first()
    if not biz:
        raise HTTPException(status_code=404, detail="Business not found")
    for field in req.model_fields_set:
        setattr(biz, field, getattr(req, field))
    db.commit()
    return {"ok": True}


@router.delete("/businesses/{biz_id}")
def delete_business(
    biz_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    _require_admin(user)
    biz = db.query(Business).filter(Business.id == biz_id).first()
    if not biz:
        raise HTTPException(status_code=404, detail="Business not found")
    db.delete(biz)
    db.commit()
    return {"ok": True}
