from fastapi import APIRouter, HTTPException
from app import services
from app.schemas import QueryRequest, QueryResponse

router = APIRouter(prefix="/api/query", tags=["query"])


@router.post("", response_model=QueryResponse)
def nl_query(req: QueryRequest):
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty.")
    return services.run_query(query=req.query, store_id=req.store_id)