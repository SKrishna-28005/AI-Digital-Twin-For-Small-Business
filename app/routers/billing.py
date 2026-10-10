"""Billing routes: plans, checkout (card/UPI/netbanking/bank transfer), payment methods, invoices."""
from __future__ import annotations

import re
import secrets
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import accounts
from app.catalog import PLANS, PLAN_ORDER
from app.db import get_db
from app.models import Invoice, PaymentMethod, Subscription, User
from app.schemas import CardInput, PaymentMethodOut, SubscribeRequest, UpiInput, NetbankingInput
from app.security import get_current_user

router = APIRouter(prefix="/api/billing", tags=["billing"])

# Separation-of-concerns note: `_store_pm_for_method` returns a PaymentMethod for
# card/UPI/netbanking. Bank transfers are manual-verification only (no stored method),
# so the subscription flips to `pending` until an admin verifies the transfer.

BANK_TRANSFER_INSTRUCTIONS: dict = {
    "bank": "Demo Bank Ltd.",
    "account_name": "AI Digital Twin Payments Pvt. Ltd.",
    "account_number": "001122334455",
    "ifsc": "DEMO0000001",
    "beneficiary_type": "Current account",
    "note": "Keep the invoice number as the transfer reference so we can match your payment.",
}


def _luhn_ok(number: str) -> bool:
    digits = [int(c) for c in number if c.isdigit()]
    if len(digits) < 12 or len(digits) > 19:
        return False
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def _brand(number: str) -> str:
    n = number.replace(" ", "")
    if n.startswith(("34", "37")):
        return "amex"
    if n.startswith("4"):
        return "visa"
    if n[:2] in {"51", "52", "53", "54", "55"}:
        return "mastercard"
    if n.startswith(("60", "65")):
        return "discover"
    return "card"


def _new_number(prefix: str) -> str:
    return prefix + "_" + secrets.token_hex(8)


def _store_card(db: Session, user: User, card: CardInput, make_default: bool) -> PaymentMethod:
    digits = "".join(c for c in card.number if c.isdigit())
    if not _luhn_ok(digits):
        raise HTTPException(status_code=400, detail="That card number is not valid.")
    if make_default:
        db.query(PaymentMethod).filter(PaymentMethod.user_id == user.id).update(
            {"is_default": False}
        )
    pm = PaymentMethod(
        user_id=user.id,
        kind="card",
        brand=_brand(digits),
        last4=digits[-4:],
        exp_month=card.exp_month,
        exp_year=card.exp_year,
        holder=card.holder,
        details="",
        token="pm_" + secrets.token_hex(8),
        is_default=make_default,
    )
    db.add(pm)
    db.commit()
    db.refresh(pm)
    return pm


def _store_upi(db: Session, user: User, upi: UpiInput, make_default: bool) -> PaymentMethod:
    if make_default:
        db.query(PaymentMethod).filter(PaymentMethod.user_id == user.id).update(
            {"is_default": False}
        )
    pm = PaymentMethod(
        user_id=user.id,
        kind="upi",
        brand="upi",
        last4=upi.vpa[-4:],
        exp_month=1,
        exp_year=2030,
        holder=upi.vpa,
        details=upi.vpa,
        token="payu_" + secrets.token_hex(8),
        is_default=make_default,
    )
    db.add(pm)
    db.commit()
    db.refresh(pm)
    return pm


def _store_netbanking(
    db: Session, user: User, netbanking: NetbankingInput, make_default: bool
) -> PaymentMethod:
    slug = re.sub(r"[^a-z0-9]+", "", netbanking.bank.lower())[:20] or "bank"
    if make_default:
        db.query(PaymentMethod).filter(PaymentMethod.user_id == user.id).update(
            {"is_default": False}
        )
    pm = PaymentMethod(
        user_id=user.id,
        kind="netbanking",
        brand=slug,
        last4="····",
        exp_month=1,
        exp_year=2030,
        holder=netbanking.bank,
        details=netbanking.bank,
        token="payu_" + secrets.token_hex(8),
        is_default=make_default,
    )
    db.add(pm)
    db.commit()
    db.refresh(pm)
    return pm


def _method_label(req: SubscribeRequest, pm: PaymentMethod | None) -> str:
    if req.method == "bank_transfer":
        return "Bank transfer"
    if pm is None:
        return req.method
    if req.method == "card":
        return f"Card ···· {pm.last4}"
    if req.method == "upi":
        return f"UPI · {pm.details}"
    return f"Netbanking · {pm.details}"


def _serialize_pm(pm: PaymentMethod) -> dict:
    return {
        "id": pm.id,
        "kind": pm.kind,
        "brand": pm.brand,
        "last4": pm.last4,
        "exp_month": pm.exp_month,
        "exp_year": pm.exp_year,
        "holder": pm.holder,
        "details": pm.details,
        "is_default": pm.is_default,
    }


@router.get("/plans")
def list_plans() -> list[dict]:
    return [PLANS[p] for p in PLAN_ORDER]


@router.get("/subscription")
def get_subscription(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> dict:
    sub = accounts.ensure_subscription(db, user)
    return accounts.serialize_subscription(sub) or {}


@router.post("/subscribe")
def subscribe(
    req: SubscribeRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    plan = PLANS[req.plan]
    now = datetime.utcnow()
    sub = accounts.ensure_subscription(db, user)

    if req.method == "bank_transfer":
        sub.plan = req.plan
        sub.status = "pending"
        sub.price_cents = plan["price_cents"]
        sub.canceled_at = None
        db.commit()
        db.refresh(sub)
        invoice = Invoice(
            user_id=user.id,
            number=f"INV-{now:%Y%m}-{secrets.token_hex(3).upper()}",
            plan=req.plan,
            amount_cents=plan["price_cents"],
            status="pending",
            payment_method="Bank transfer",
            period_start=now,
            period_end=None,
        )
        db.add(invoice)
        db.commit()
        return accounts.serialize_subscription(sub) or {}

    # Card / UPI / netbanking: capture + activate immediately.
    pm: PaymentMethod | None = None
    if req.method == "card":
        default_pm = (
            db.query(PaymentMethod)
            .filter(PaymentMethod.user_id == user.id, PaymentMethod.is_default.is_(True))
            .first()
        )
        if req.card is not None:
            pm = _store_card(db, user, req.card, make_default=True)
        elif default_pm is not None:
            pm = default_pm
        else:
            raise HTTPException(status_code=400, detail="Add a payment method to subscribe.")
    elif req.method == "upi":
        if req.upi is None:
            raise HTTPException(status_code=400, detail="UPI details are required.")
        pm = _store_upi(db, user, req.upi, make_default=True)
    elif req.method == "netbanking":
        if req.netbanking is None:
            raise HTTPException(status_code=400, detail="Netbanking details are required.")
        pm = _store_netbanking(db, user, req.netbanking, make_default=True)

    sub.plan = req.plan
    sub.status = "active"
    sub.price_cents = plan["price_cents"]
    sub.current_period_end = now + timedelta(days=30)
    sub.canceled_at = None
    db.commit()
    db.refresh(sub)

    period_end = sub.current_period_end or (now + timedelta(days=30))
    invoice = Invoice(
        user_id=user.id,
        number=f"INV-{now:%Y%m}-{secrets.token_hex(3).upper()}",
        plan=req.plan,
        amount_cents=plan["price_cents"],
        status="paid",
        payment_method=_method_label(req, pm),
        card_last4=pm.last4 if pm else "",
        period_start=now,
        period_end=period_end,
    )
    db.add(invoice)
    db.commit()
    return accounts.serialize_subscription(sub) or {}


@router.post("/cancel")
def cancel(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> dict:
    sub = accounts.ensure_subscription(db, user)
    sub.status = "canceled"
    sub.canceled_at = datetime.utcnow()
    db.commit()
    db.refresh(sub)
    return accounts.serialize_subscription(sub) or {}


@router.get("/transfer-instructions")
def bank_transfer_instructions(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> dict:
    """Static account details for manual bank transfers + the matching pending invoice."""
    pending = (
        db.query(Invoice)
        .filter(Invoice.user_id == user.id, Invoice.status == "pending")
        .order_by(Invoice.id.desc())
        .first()
    )
    return {
        **BANK_TRANSFER_INSTRUCTIONS,
        "amount_cents": pending.amount_cents if pending else None,
        "invoice": pending.number if pending else None,
    }


@router.post("/transfer/{invoice_id}/verify")
def verify_bank_transfer(
    invoice_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Manually verify a bank transfer and activate the subscription (demo of the admin step)."""
    inv = (
        db.query(Invoice)
        .filter(Invoice.id == invoice_id, Invoice.user_id == user.id)
        .first()
    )
    if inv is None:
        raise HTTPException(status_code=404, detail="Invoice not found.")
    if inv.status != "pending":
        raise HTTPException(status_code=400, detail="That invoice is not awaiting verification.")
    sub = accounts.ensure_subscription(db, user)
    if sub.status != "pending":
        raise HTTPException(status_code=400, detail="No pending subscription to activate.")
    now = datetime.utcnow()
    sub.status = "active"
    sub.current_period_end = now + timedelta(days=30)
    sub.canceled_at = None
    inv.status = "paid"
    inv.period_end = sub.current_period_end
    db.commit()
    db.refresh(sub)
    return accounts.serialize_subscription(sub) or {}


@router.get("/payment-methods", response_model=list[PaymentMethodOut])
def list_payment_methods(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[dict]:
    rows = (
        db.query(PaymentMethod)
        .filter(PaymentMethod.user_id == user.id)
        .order_by(PaymentMethod.is_default.desc(), PaymentMethod.id.desc())
        .all()
    )
    return [_serialize_pm(pm) for pm in rows]


@router.post("/payment-methods", response_model=PaymentMethodOut)
def add_payment_method(
    card: CardInput,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    existing = db.query(PaymentMethod).filter(PaymentMethod.user_id == user.id).count()
    pm = _store_card(db, user, card, make_default=existing == 0)
    return _serialize_pm(pm)


@router.post("/payment-methods/{pm_id}/default", response_model=PaymentMethodOut)
def set_default(
    pm_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    pm = (
        db.query(PaymentMethod)
        .filter(PaymentMethod.id == pm_id, PaymentMethod.user_id == user.id)
        .first()
    )
    if pm is None:
        raise HTTPException(status_code=404, detail="Payment method not found.")
    db.query(PaymentMethod).filter(PaymentMethod.user_id == user.id).update(
        {"is_default": False}
    )
    pm.is_default = True
    db.commit()
    db.refresh(pm)
    return _serialize_pm(pm)


@router.delete("/payment-methods/{pm_id}")
def delete_payment_method(
    pm_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    pm = (
        db.query(PaymentMethod)
        .filter(PaymentMethod.id == pm_id, PaymentMethod.user_id == user.id)
        .first()
    )
    if pm is None:
        raise HTTPException(status_code=404, detail="Payment method not found.")
    db.delete(pm)
    db.commit()
    return {"ok": True}


@router.get("/invoices")
def list_invoices(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[dict]:
    rows = (
        db.query(Invoice)
        .filter(Invoice.user_id == user.id)
        .order_by(Invoice.id.desc())
        .all()
    )
    return [
        {
            "id": inv.id,
            "number": inv.number,
            "plan": inv.plan,
            "amount_cents": inv.amount_cents,
            "status": inv.status,
            "payment_method": inv.payment_method or "Card",
            "card_last4": inv.card_last4,
            "created_at": inv.created_at.isoformat(),
            "period_end": inv.period_end.isoformat() if inv.period_end else None,
        }
        for inv in rows
    ]