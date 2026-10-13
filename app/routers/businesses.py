"""Tenant-scoped business routes: list, create, fetch, delete."""
from __future__ import annotations

import re
import secrets

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import case
from sqlalchemy.orm import Session

from app import accounts
from app.catalog import BUSINESS_TEMPLATES, plan_features, template_to_config
from app.db import get_db
from app.models import Business, User
from app.schemas import BusinessCreate
from app.security import get_current_user, get_subscription, require_active_plan

router = APIRouter(prefix="/api/businesses", tags=["businesses"])


def _serialize(biz: Business) -> dict:
    cfg = biz.as_config()
    cfg["business_type"] = biz.business_type
    return cfg


@router.get("/templates")
def list_templates() -> list[dict]:
    return [
        {"business_type": key, "label": tpl["label"], **{k: v for k, v in tpl.items() if k not in ("label", "business_type")}}
        for key, tpl in BUSINESS_TEMPLATES.items()
    ]


@router.get("")
def list_businesses(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[dict]:
    rows = (
        db.query(Business)
        .filter(Business.owner_id == user.id)
        .order_by(
            case((Business.store_id == "demo_online_d2c", 0), else_=1),
            Business.id.asc(),
        )
        .all()
    )
    return [_serialize(b) for b in rows]


@router.post("")
def create_business(
    req: BusinessCreate,
    user: User = Depends(require_active_plan),
    db: Session = Depends(get_db),
) -> dict:
    sub = get_subscription(db, user)
    feats = plan_features(sub.plan, sub.status)
    limit = feats["max_businesses"]
    count = db.query(Business).filter(Business.owner_id == user.id).count()
    if limit is not None and count >= limit:
        raise HTTPException(
            status_code=402,
            detail=f"Your {sub.plan} plan allows {limit} business(es). Upgrade to add more.",
        )

    cfg = template_to_config(req.business_type)
    if req.base_price is not None:
        cfg["base_price"] = req.base_price
    if req.base_marketing_spend is not None:
        cfg["base_marketing_spend"] = req.base_marketing_spend
    if req.base_staff_count is not None:
        cfg["base_staff_count"] = req.base_staff_count

    slug = re.sub(r"[^a-z0-9]+", "_", req.name.lower()).strip("_")[:40] or "business"
    store_id = f"{slug}_{secrets.token_hex(3)}"

    biz = Business(
        owner_id=user.id,
        store_id=store_id,
        name=req.name,
        region=req.region,
        **cfg,
    )
    db.add(biz)
    db.commit()
    db.refresh(biz)
    return _serialize(biz)


@router.get("/{store_id}")
def get_business(
    store_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return _serialize(accounts.get_owned_business(db, user, store_id))


@router.delete("/{store_id}")
def delete_business(
    store_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    biz = accounts.get_owned_business(db, user, store_id)
    db.delete(biz)
    db.commit()
    return {"ok": True}
