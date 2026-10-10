from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import accounts, services
from app.db import get_db
from app.models import User
from app.schemas import OptimizeRequest, OptimizeResponse
from app.security import require_capability

router = APIRouter(prefix="/api/optimize", tags=["optimize"])


@router.post("", response_model=OptimizeResponse)
def optimize_levers(
    req: OptimizeRequest,
    user: User = Depends(require_capability("optimize")),
    db: Session = Depends(get_db),
):
    biz = accounts.get_owned_business(db, user, req.store_id)
    return services.run_optimization(
        store_id=req.store_id,
        mode=req.mode,
        lever=req.lever,
        range_min=req.range_min,
        range_max=req.range_max,
        total_budget=req.total_budget,
        channels=req.channels,
        horizon_days=req.horizon_days,
        business_config=biz.as_config(),
        channel_params=req.channel_params,
        min_share=req.min_share,
        max_share=req.max_share,
    )
