from fastapi import APIRouter, HTTPException, Query
from app import services
from app.schemas import ForecastResponse

router = APIRouter(prefix="/api/forecast", tags=["forecast"])


@router.get("/{store_id}", response_model=ForecastResponse)
def get_forecast(
    store_id: str,
    horizon_days: int = Query(default=30, ge=1, le=90),
    model: str = Query(default="xgboost", pattern="^(xgboost)$"),
):
    if model != "xgboost":
        raise HTTPException(status_code=400, detail="Only the xgboost model is implemented.")
    forecast = services.baseline_forecast(store_id, horizon_days)
    return {
        "store_id": store_id,
        "model": model,
        "horizon_days": horizon_days,
        "forecast": forecast,
    }