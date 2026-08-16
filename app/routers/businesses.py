from fastapi import APIRouter, HTTPException
from app import services
from app.schemas import Business

router = APIRouter(prefix="/api/businesses", tags=["businesses"])


@router.get("", response_model=list[Business])
def list_businesses() -> list[dict]:
    return services.get_businesses()


@router.get("/{business_id}", response_model=Business)
def get_business(business_id: str) -> dict:
    return services.get_business(business_id)