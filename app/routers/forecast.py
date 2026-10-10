from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app import accounts, services
from app.db import get_db
from app.models import User
from app.schemas import ForecastResponse
from app.security import require_active_plan

router = APIRouter(prefix="/api/forecast", tags=["forecast"])


@router.get("/{store_id}", response_model=ForecastResponse)
def get_forecast(
    store_id: str,
    horizon_days: int = Query(default=30, ge=1, le=90),
    model: str = Query(default="xgboost", pattern="^(xgboost)$"),
    user: User = Depends(require_active_plan),
    db: Session = Depends(get_db),
):
    if model != "xgboost":
        raise HTTPException(status_code=400, detail="Only the xgboost model is implemented.")
    accounts.get_owned_business(db, user, store_id)
    forecast = services.baseline_forecast(store_id, horizon_days)
    return {
        "store_id": store_id,
        "model": model,
        "horizon_days": horizon_days,
        "forecast": forecast,
    }
