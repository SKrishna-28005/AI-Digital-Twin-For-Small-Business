"""ORM models: users, tenants (businesses), subscriptions, payment methods, invoices."""
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def _now() -> datetime:
    return datetime.utcnow()


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200), default="")
    picture: Mapped[str] = mapped_column(String(1024), default="")
    google_sub: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    # PBKDF2 hash for email/password accounts; empty for Google-only users.
    password_hash: Mapped[str] = mapped_column(String(255), default="")
    is_active: Mapped[bool] = mapped_column(default=True)
    is_admin: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    businesses: Mapped[list["Business"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )
    subscription: Mapped["Subscription | None"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    payment_methods: Mapped[list["PaymentMethod"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Business(Base):
    """A tenant-scoped store. Carries the full simulator configuration."""

    __tablename__ = "businesses"
    __table_args__ = (UniqueConstraint("owner_id", "store_id", name="uq_owner_store"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    store_id: Mapped[str] = mapped_column(String(120), index=True)
    name: Mapped[str] = mapped_column(String(200))
    region: Mapped[str] = mapped_column(String(120), default="")
    business_type: Mapped[str] = mapped_column(String(60), default="cafe")

    base_price: Mapped[float] = mapped_column(Float, default=5.0)
    price_elasticity: Mapped[float] = mapped_column(Float, default=-1.2)
    base_marketing_spend: Mapped[float] = mapped_column(Float, default=100.0)
    marketing_max_lift: Mapped[float] = mapped_column(Float, default=0.6)
    marketing_k: Mapped[float] = mapped_column(Float, default=300.0)
    base_staff_count: Mapped[int] = mapped_column(Integer, default=4)
    staff_productivity: Mapped[float] = mapped_column(Float, default=40.0)
    wage_per_employee: Mapped[float] = mapped_column(Float, default=120.0)
    fixed_costs: Mapped[float] = mapped_column(Float, default=300.0)
    cogs_ratio: Mapped[float] = mapped_column(Float, default=0.30)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    owner: Mapped[User] = relationship(back_populates="businesses")

    def as_config(self) -> dict:
        """Return the dict shape the simulator/optimizer engines expect."""
        return {
            "business_id": self.store_id,
            "name": self.name,
            "region": self.region,
            "base_price": self.base_price,
            "price_elasticity": self.price_elasticity,
            "base_marketing_spend": self.base_marketing_spend,
            "marketing_max_lift": self.marketing_max_lift,
            "marketing_k": self.marketing_k,
            "base_staff_count": self.base_staff_count,
            "staff_productivity": self.staff_productivity,
            "wage_per_employee": self.wage_per_employee,
            "fixed_costs": self.fixed_costs,
            "cogs_ratio": self.cogs_ratio,
        }


class Subscription(Base):
    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True
    )
    plan: Mapped[str] = mapped_column(String(32), default="starter")
    status: Mapped[str] = mapped_column(String(32), default="trialing")
    price_cents: Mapped[int] = mapped_column(Integer, default=0)

    trial_end: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    current_period_end: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    canceled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now)

    user: Mapped[User] = relationship(back_populates="subscription")


class PaymentMethod(Base):
    __tablename__ = "payment_methods"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    # card | upi | netbanking
    kind: Mapped[str] = mapped_column(String(16), default="card")
    brand: Mapped[str] = mapped_column(String(32), default="card")
    last4: Mapped[str] = mapped_column(String(4), default="0000")
    exp_month: Mapped[int] = mapped_column(Integer, default=1)
    exp_year: Mapped[int] = mapped_column(Integer, default=2030)
    holder: Mapped[str] = mapped_column(String(200), default="")
    # UPI VPA or bank name for non-card methods.
    details: Mapped[str] = mapped_column(String(200), default="")
    # Mock processor token (never a real PAN).
    token: Mapped[str] = mapped_column(String(64), default="")
    is_default: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    user: Mapped[User] = relationship(back_populates="payment_methods")


class Invoice(Base):
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    number: Mapped[str] = mapped_column(String(40))
    plan: Mapped[str] = mapped_column(String(32))
    amount_cents: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(24), default="paid")
    # Human label of how it was paid, e.g. "Card ···· 4242".
    payment_method: Mapped[str] = mapped_column(String(64), default="")
    card_last4: Mapped[str] = mapped_column(String(4), default="")
    period_start: Mapped[datetime] = mapped_column(DateTime, default=_now)
    period_end: Mapped[datetime] = mapped_column(DateTime, default=_now)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
