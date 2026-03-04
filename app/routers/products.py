from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.exceptions import ProductNotFoundError
from app.generated.models import (
    ErrorResponse,
    ProductCreate,
    ProductPageResponse,
    ProductResponse,
    ProductUpdate,
)
from app.models.product import Product
from app.security import RoleChecker, get_current_user_token_payload

router = APIRouter(prefix="/products", tags=["Products"])

def _to_response(p: Product) -> ProductResponse:
                                                                       
    return ProductResponse(
        id=p.id,
        name=p.name,
        description=p.description,
        price=p.price,
        stock=p.stock,
        category=p.category,
        status=p.status,
        seller_id=p.seller_id,
        created_at=p.created_at,
        updated_at=p.updated_at,
    )

@router.post(
    "/",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
    responses={400: {"model": ErrorResponse}},
)
async def create_product(
    body: ProductCreate,
    db: AsyncSession = Depends(get_db),
    token_payload: dict = Depends(RoleChecker(["SELLER", "ADMIN"]))
):
    product = Product(
        name=body.name,
        description=body.description,
        price=body.price,
        stock=body.stock,
        category=body.category,
        seller_id=UUID(token_payload["sub"])
    )
    db.add(product)
    await db.commit()
    await db.refresh(product)
    return _to_response(product)

@router.get(
    "/{id}",
    response_model=ProductResponse,
    responses={404: {"model": ErrorResponse}},
)
async def get_product(id: UUID, db: AsyncSession = Depends(get_db)):
    product = await db.get(Product, id)
    if not product:
        raise ProductNotFoundError(str(id))
    return _to_response(product)

@router.get("", response_model=ProductPageResponse)
async def get_products(
    page: int = Query(0, ge=0, description="Номер страницы (с 0)"),
    size: int = Query(20, ge=1, le=100, description="Размер страницы"),
    status_filter: str | None = Query(
        None, alias="status", description="Фильтр по статусу"
    ),
    category: str | None = Query(
        None, description="Фильтр по категории (точное совпадение)"
    ),
    db: AsyncSession = Depends(get_db),
):
    query = select(Product)
    count_query = select(func.count()).select_from(Product)

    if status_filter:
        query = query.where(Product.status == status_filter)
        count_query = count_query.where(Product.status == status_filter)
    if category:
        query = query.where(Product.category == category)
        count_query = count_query.where(Product.category == category)

    total = await db.scalar(count_query)

    query = query.offset(page * size).limit(size).order_by(Product.created_at.desc())
    result = await db.execute(query)
    products = result.scalars().all()

    return ProductPageResponse(
        content=[_to_response(p) for p in products],
        total_elements=total,
        page=page,
        size=size,
    )

@router.put(
    "/{id}",
    response_model=ProductResponse,
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
    },
)
async def update_product(
    id: UUID,
    body: ProductUpdate,
    db: AsyncSession = Depends(get_db),
    token_payload: dict = Depends(RoleChecker(["SELLER", "ADMIN"]))
):
    product = await db.get(Product, id)
    if not product:
        raise ProductNotFoundError(str(id))

    if token_payload["role"] == "SELLER" and product.seller_id != UUID(token_payload["sub"]):
         from app.exceptions import AppException
         raise AppException(
             error_code="ACCESS_DENIED",
             message="Sellers can only update their own products",
             status_code=status.HTTP_403_FORBIDDEN
         )

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(product, field, value)

    await db.commit()
    await db.refresh(product)
    return _to_response(product)

@router.delete(
    "/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"model": ErrorResponse}},
)
async def delete_product(
    id: UUID, 
    db: AsyncSession = Depends(get_db),
    token_payload: dict = Depends(RoleChecker(["SELLER", "ADMIN"]))
):
                                                              
    product = await db.get(Product, id)
    if not product:
        raise ProductNotFoundError(str(id))

    if token_payload["role"] == "SELLER" and product.seller_id != UUID(token_payload["sub"]):
         from app.exceptions import AppException
         raise AppException(
             error_code="ACCESS_DENIED",
             message="Sellers can only delete their own products",
             status_code=status.HTTP_403_FORBIDDEN
         )

    product.status = "ARCHIVED"
    await db.commit()
