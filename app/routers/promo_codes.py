from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID, uuid4
from datetime import datetime, timezone

from app.database import get_db
from app.generated.models import PromoCodeCreate, PromoCodeResponse, ErrorResponse
from app.models.extended import PromoCode
from app.security import RoleChecker

router = APIRouter(prefix="/promo-codes", tags=["PromoCodes"])

@router.post(
    "/",
    response_model=PromoCodeResponse,
    status_code=status.HTTP_201_CREATED,
    responses={400: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
async def create_promo_code(
    body: PromoCodeCreate,
    db: AsyncSession = Depends(get_db),
    token_payload: dict = Depends(RoleChecker(["SELLER", "ADMIN"]))
):
    promo = PromoCode(
        code=body.code,
        discount_type="PERCENTAGE",
        discount_value=body.discount_percent,
        min_order_amount=body.min_order_amount,
        max_uses=body.usage_limit,
        current_uses=0,
        active=True,
        valid_until=body.expires_at
    )
    db.add(promo)
    await db.commit()
    await db.refresh(promo)
    
    return PromoCodeResponse(
        id=promo.id,
        code=promo.code,
        discount_percent=promo.discount_value,
        min_order_amount=promo.min_order_amount,
        usage_limit=promo.max_uses,
        usage_count=promo.current_uses,
        is_active=promo.active,
        expires_at=promo.valid_until,
        created_at=promo.created_at
    )
