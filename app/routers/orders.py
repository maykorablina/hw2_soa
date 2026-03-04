from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Header, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import (
    ORDER_CREATE_RATE_LIMIT_MINUTES,
    ORDER_UPDATE_RATE_LIMIT_MINUTES,
)
from app.database import get_db
from app.exceptions import (
    AppException,
    InsufficientStockError,
    OrderHasActiveError,
    OrderLimitExceededError,
    ProductInactiveError,
    ProductNotFoundError,
    PromoCodeInvalidError,
    PromoCodeMinAmountError,
)
from app.generated.models import OrderCreate, OrderItemResponse, OrderResponse, ErrorResponse
from app.models.extended import OrderItem, PromoCode, UserOperation
from app.models.order import Order
from app.models.product import Product
from app.models.product import Product
from app.security import RoleChecker, get_current_user_token_payload

router = APIRouter(prefix="/orders", tags=["Orders"])

def _to_response(o: Order) -> OrderResponse:
    return OrderResponse(
        id=o.id,
        user_id=o.user_id,
        status=o.status,
        promo_code=o.promo_code_id,                                                                                                                                
        total_amount=o.total_amount,
        discount_amount=o.discount_amount,
        final_amount=o.total_amount - o.discount_amount,
        items=[
            OrderItemResponse(
                id=item.id,
                product_id=item.product_id,
                quantity=item.quantity,
                price_at_purchase=item.price_at_order,
            )
            for item in o.items
        ],
        created_at=o.created_at,
        updated_at=o.updated_at,
    )

@router.post(
    "/",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_order(
    body: OrderCreate,
    db: AsyncSession = Depends(get_db),
    token_payload: dict = Depends(RoleChecker(["USER", "ADMIN"]))
):
    user_id = UUID(token_payload["sub"])

    time_threshold = datetime.now(timezone.utc) - timedelta(minutes=ORDER_CREATE_RATE_LIMIT_MINUTES)
    
    last_op_query = (
        select(UserOperation)
        .where(
            UserOperation.user_id == user_id,
            UserOperation.operation_type == "CREATE_ORDER",
            UserOperation.created_at >= time_threshold
        )
        .order_by(UserOperation.created_at.desc())
        .limit(1)
    )
    last_op = await db.scalar(last_op_query)
    
    if last_op:
        raise OrderLimitExceededError(str(user_id))

    active_order_query = (
        select(Order)
        .where(
            Order.user_id == user_id,
            Order.status.in_(["CREATED", "PAYMENT_PENDING"])
        )
        .limit(1)
    )
    active_order = await db.scalar(active_order_query)
    if active_order:
        raise OrderHasActiveError(str(user_id))

    item_requests = {item.product_id: item.quantity for item in body.items}
    
    products_query = select(Product).where(Product.id.in_(item_requests.keys()))
    products_result = await db.execute(products_query)
    found_products = {p.id: p for p in products_result.scalars().all()}
    
    insufficient_stock_details = {}

    for req_product_id, req_quantity in item_requests.items():
        if req_product_id not in found_products:
            raise ProductNotFoundError(str(req_product_id))
            
        product = found_products[req_product_id]
        if product.status != "ACTIVE":
            raise ProductInactiveError(str(req_product_id))
            
        if product.stock < req_quantity:
            insufficient_stock_details[str(req_product_id)] = (
                f"requested: {req_quantity}, available: {product.stock}"
            )

    if insufficient_stock_details:
        raise InsufficientStockError(details=insufficient_stock_details)

    total_amount = sum(
        found_products[pid].price * quantity 
        for pid, quantity in item_requests.items()
    )
    
    discount_amount = 0.0
    promo_code_id = None
    
    if body.promo_code:
                       
        promo_query = select(PromoCode).where(PromoCode.code == body.promo_code)
        promo = await db.scalar(promo_query)
        
        now = datetime.now(timezone.utc)
        
        is_valid = True
        if not promo:
            is_valid = False
        elif not promo.active:
            is_valid = False
        elif promo.max_uses is not None and promo.current_uses >= promo.max_uses:
            is_valid = False
        elif promo.valid_from and now < promo.valid_from:
            is_valid = False
        elif promo.valid_until and now > promo.valid_until:
            is_valid = False
            
        if not is_valid:
            raise PromoCodeInvalidError(body.promo_code)
            
        if promo.min_order_amount is not None and total_amount < promo.min_order_amount:
            raise PromoCodeMinAmountError(body.promo_code, float(promo.min_order_amount))
            
        if promo.discount_type == "PERCENTAGE":
            calc_discount = total_amount * promo.discount_value / 100
                          
            max_discount = total_amount * 70 / 100
            discount_amount = min(calc_discount, max_discount)
        elif promo.discount_type == "FIXED_AMOUNT":
            discount_amount = min(promo.discount_value, total_amount)
            
        total_amount -= discount_amount
        promo_code_id = promo.id
        
        promo.current_uses += 1
    
    new_order = Order(
        user_id=user_id,
        status="CREATED",
        promo_code_id=promo_code_id,
        total_amount=total_amount,
        discount_amount=discount_amount,
    )
    db.add(new_order)
    
    for pid, quantity in item_requests.items():
        product = found_products[pid]
        
        product.stock -= quantity
        
        order_item = OrderItem(
            order=new_order,
            product_id=pid,
            quantity=quantity,
            price_at_order=product.price
        )
        db.add(order_item)
        
    user_op = UserOperation(
        user_id=user_id,
        operation_type="CREATE_ORDER"
    )
    db.add(user_op)
    
    await db.commit()
    
    await db.refresh(new_order, ["items"])
    
    return _to_response(new_order)

@router.get(
    "/{id}",
    response_model=OrderResponse,
    responses={404: {"model": ErrorResponse}},
)
async def get_order(
    id: UUID,
    db: AsyncSession = Depends(get_db),
    token_payload: dict = Depends(RoleChecker(["USER", "ADMIN"]))
):
    order_query = select(Order).options(selectinload(Order.items)).where(Order.id == id)
    order = await db.scalar(order_query)
    
    if not order:
        raise AppException(
            error_code="ORDER_NOT_FOUND",
            message=f"Order {id} not found",
            status_code=status.HTTP_404_NOT_FOUND
        )

    if token_payload["role"] == "USER" and order.user_id != UUID(token_payload["sub"]):
        raise AppException(
            error_code="ACCESS_DENIED",
            message="You can only view your own orders",
            status_code=status.HTTP_403_FORBIDDEN
        )
        
    return _to_response(order)

@router.put(
    "/{id}",
    response_model=OrderResponse,
    status_code=status.HTTP_200_OK,
)
async def update_order(
    id: UUID,
    body: OrderCreate,
    db: AsyncSession = Depends(get_db),
    token_payload: dict = Depends(RoleChecker(["USER", "ADMIN"]))
):
    user_id = UUID(token_payload["sub"])

    order_query = select(Order).options(selectinload(Order.items)).where(Order.id == id)
    order = await db.scalar(order_query)
    
    if not order:
        raise AppException(
            error_code="ORDER_NOT_FOUND",
            message=f"Order {id} not found",
            status_code=status.HTTP_404_NOT_FOUND
        )

    if order.user_id != user_id:
        raise AppException(
            error_code="ORDER_OWNERSHIP_VIOLATION",
            message="You do not own this order",
            status_code=status.HTTP_403_FORBIDDEN
        )

    if order.status != "CREATED":
        raise AppException(
            error_code="INVALID_STATE_TRANSITION",
            message="Update allowed only in CREATED state",
            status_code=status.HTTP_409_CONFLICT
        )

    time_threshold = datetime.now(timezone.utc) - timedelta(minutes=ORDER_UPDATE_RATE_LIMIT_MINUTES)
    
    last_op_query = (
        select(UserOperation)
        .where(
            UserOperation.user_id == user_id,
            UserOperation.operation_type == "UPDATE_ORDER",
            UserOperation.created_at >= time_threshold
        )
        .order_by(UserOperation.created_at.desc())
        .limit(1)
    )
    last_op = await db.scalar(last_op_query)
    
    if last_op:
        raise OrderLimitExceededError(str(user_id))

    old_items_map = {item.product_id: item.quantity for item in order.items}
    new_items_map = {item.product_id: item.quantity for item in body.items}
    
    all_product_ids = set(old_items_map.keys()).union(new_items_map.keys())
    
    products_query = select(Product).where(Product.id.in_(all_product_ids))
    products_result = await db.execute(products_query)
    found_products = {p.id: p for p in products_result.scalars().all()}
    
    for old_pid, old_qty in old_items_map.items():
        if old_pid in found_products:
            found_products[old_pid].stock += old_qty

    insufficient_stock_details = {}
    for req_pid, req_qty in new_items_map.items():
        if req_pid not in found_products:
            raise ProductNotFoundError(str(req_pid))
            
        product = found_products[req_pid]
        if product.status != "ACTIVE":
            raise ProductInactiveError(str(req_pid))
            
        if product.stock < req_qty:
            insufficient_stock_details[str(req_pid)] = (
                f"requested: {req_qty}, available: {product.stock}"
            )

    if insufficient_stock_details:
                                                             
        raise InsufficientStockError(details=insufficient_stock_details)

    for req_pid, req_qty in new_items_map.items():
        found_products[req_pid].stock -= req_qty

    for item in order.items:
        await db.delete(item)
    
    total_amount = sum(
        found_products[pid].price * quantity 
        for pid, quantity in new_items_map.items()
    )
    
    discount_amount = 0.0
    
    promo_code_id = order.promo_code_id
    if promo_code_id:
        promo_query = select(PromoCode).where(PromoCode.id == promo_code_id)
        promo = await db.scalar(promo_query)
        
        if promo:
            now = datetime.now(timezone.utc)
            is_valid = True
            
            if not promo.active:
                is_valid = False
                                                                                                     
            if promo.valid_from and now < promo.valid_from:
                is_valid = False
            if promo.valid_until and now > promo.valid_until:
                is_valid = False
            if promo.min_order_amount is not None and total_amount < promo.min_order_amount:
                is_valid = False
                
            if is_valid:
                                      
                if promo.discount_type == "PERCENTAGE":
                    calc_discount = total_amount * promo.discount_value / 100
                    max_discount = total_amount * 70 / 100
                    discount_amount = min(calc_discount, max_discount)
                elif promo.discount_type == "FIXED_AMOUNT":
                    discount_amount = min(promo.discount_value, total_amount)
            else:
                                             
                promo.current_uses -= 1
                promo_code_id = None
                discount_amount = 0.0
                
    total_amount -= discount_amount
    order.promo_code_id = promo_code_id
    order.total_amount = total_amount
    order.discount_amount = discount_amount
    
    new_order_items = []
    for pid, quantity in new_items_map.items():
        new_item = OrderItem(
            order=order,
            product_id=pid,
            quantity=quantity,
            price_at_order=found_products[pid].price
        )
        db.add(new_item)
        new_order_items.append(new_item)
        
    order.items = new_order_items

    user_op = UserOperation(
        user_id=user_id,
        operation_type="UPDATE_ORDER"
    )
    db.add(user_op)
    
    await db.commit()
    await db.refresh(order, ["items"])
    
    return _to_response(order)

@router.post(
    "/{id}/cancel",
    response_model=OrderResponse,
    status_code=status.HTTP_200_OK,
)
async def cancel_order(
    id: UUID,
    db: AsyncSession = Depends(get_db),
    token_payload: dict = Depends(RoleChecker(["USER", "ADMIN"]))
):
    user_id = UUID(token_payload["sub"])

    order_query = select(Order).options(selectinload(Order.items)).where(Order.id == id)
    order = await db.scalar(order_query)
    
    if not order:
        raise AppException(
            error_code="ORDER_NOT_FOUND",
            message=f"Order {id} not found",
            status_code=status.HTTP_404_NOT_FOUND
        )

    if order.user_id != user_id:
        raise AppException(
            error_code="ORDER_OWNERSHIP_VIOLATION",
            message="You do not own this order",
            status_code=status.HTTP_403_FORBIDDEN
        )

    if order.status not in ["CREATED", "PAYMENT_PENDING"]:
        raise AppException(
            error_code="INVALID_STATE_TRANSITION",
            message="Cancellation allowed only from CREATED or PAYMENT_PENDING states",
            status_code=status.HTTP_409_CONFLICT
        )

    if order.items:
        product_ids = [item.product_id for item in order.items]
        products_query = select(Product).where(Product.id.in_(product_ids))
        products_result = await db.execute(products_query)
        found_products = {p.id: p for p in products_result.scalars().all()}
        
        for item in order.items:
            if item.product_id in found_products:
                found_products[item.product_id].stock += item.quantity

    if order.promo_code_id:
        promo_query = select(PromoCode).where(PromoCode.id == order.promo_code_id)
        promo = await db.scalar(promo_query)
        if promo:
            promo.current_uses -= 1

    order.status = "CANCELED"
    
    user_op = UserOperation(
        user_id=user_id,
        operation_type="CANCEL_ORDER"
    )
    db.add(user_op)
    
    await db.commit()
    await db.refresh(order, ["items"])
    
    return _to_response(order)
