from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import accounts, services
from app.db import get_db
from app.models import User
from app.schemas import SimulateRequest, SimulateResponse
from app.security import require_active_plan

router = APIRouter(prefix="/api/simulate", tags=["simulate"])


@router.post("", response_model=SimulateResponse)
def simulate_decision(
    req: SimulateRequest,
    user: User = Depends(require_active_plan),
    db: Session = Depends(get_db),
):
    biz = accounts.get_owned_business(db, user, req.store_id)
    return services.run_simulation(
        store_id=req.store_id,
        price_change_pct=req.price_change_pct,
        marketing_spend=req.marketing_spend,
        staff_count=req.staff_count,
        horizon_days=req.horizon_days,
        business_config=biz.as_config(),
    )
