from fastapi import APIRouter
from app import services
from app.schemas import SimulateRequest, SimulateResponse

router = APIRouter(prefix="/api/simulate", tags=["simulate"])


@router.post("", response_model=SimulateResponse)
def simulate_decision(req: SimulateRequest):
    return services.run_simulation(
        store_id=req.store_id,
        price_change_pct=req.price_change_pct,
        marketing_spend=req.marketing_spend,
        staff_count=req.staff_count,
        horizon_days=req.horizon_days,
    )