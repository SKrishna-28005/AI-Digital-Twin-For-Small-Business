from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import accounts, services
from app.db import get_db
from app.models import User
from app.schemas import QueryRequest, QueryResponse
from app.security import require_capability

router = APIRouter(prefix="/api/query", tags=["query"])


@router.post("", response_model=QueryResponse)
def nl_query(
    req: QueryRequest,
    user: User = Depends(require_capability("nl_chat")),
    db: Session = Depends(get_db),
):
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty.")
    biz = accounts.get_owned_business(db, user, req.store_id)
    return services.run_query(query=req.query, store_id=req.store_id, business_config=biz.as_config())
