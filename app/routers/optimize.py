from fastapi import APIRouter
from app import services
from app.schemas import OptimizeRequest, OptimizeResponse

router = APIRouter(prefix="/api/optimize", tags=["optimize"])


@router.post("", response_model=OptimizeResponse)
def optimize_levers(req: OptimizeRequest):
    return services.run_optimization(
        store_id=req.store_id,
        mode=req.mode,
        lever=req.lever,
        range_min=req.range_min,
        range_max=req.range_max,
        total_budget=req.total_budget,
        channels=req.channels,
        horizon_days=req.horizon_days,
        channel_params=req.channel_params,
        min_share=req.min_share,
        max_share=req.max_share,
    )