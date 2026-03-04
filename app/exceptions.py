from typing import Any

from fastapi import status

class AppException(Exception):
           
    def __init__(
        self,
        error_code: str,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        details: dict[str, Any] | None = None,
    ):
        self.error_code = error_code
        self.message = message
        self.status_code = status_code
        self.details = details
        super().__init__(message)

class ProductNotFoundError(AppException):
    def __init__(self, product_id: str | None = None):
        msg = f"Product with id={product_id} not found" if product_id else "Product not found"
        super().__init__(
            error_code="PRODUCT_NOT_FOUND",
            message=msg,
            status_code=status.HTTP_404_NOT_FOUND,
        )

class OrderNotFoundError(AppException):
    def __init__(self, order_id: str | None = None):
        msg = f"Order with id={order_id} not found" if order_id else "Order not found"
        super().__init__(
            error_code="ORDER_NOT_FOUND",
            message=msg,
            status_code=status.HTTP_404_NOT_FOUND,
        )

class ProductInactiveError(AppException):
    def __init__(self, product_id: str):
        super().__init__(
            error_code="PRODUCT_INACTIVE",
            message=f"Product with id={product_id} is inactive or archived",
            status_code=status.HTTP_409_CONFLICT,
        )

class OrderHasActiveError(AppException):
    def __init__(self, user_id: str):
        super().__init__(
            error_code="ORDER_HAS_ACTIVE",
            message=f"User {user_id} already has an active order",
            status_code=status.HTTP_409_CONFLICT,
        )

class InvalidStateTransitionError(AppException):
    def __init__(self, from_state: str, to_state: str):
        super().__init__(
            error_code="INVALID_STATE_TRANSITION",
            message=f"Invalid transition from {from_state} to {to_state}",
            status_code=status.HTTP_409_CONFLICT,
        )

class InsufficientStockError(AppException):
    def __init__(self, details: dict[str, str]):
        super().__init__(
            error_code="INSUFFICIENT_STOCK",
            message="Insufficient stock for one or more products",
            status_code=status.HTTP_409_CONFLICT,
            details=details,
        )

class PromoCodeInvalidError(AppException):
    def __init__(self, code: str):
        super().__init__(
            error_code="PROMO_CODE_INVALID",
            message=f"Promo code {code} is invalid, inactive, or expired",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )

class PromoCodeMinAmountError(AppException):
    def __init__(self, code: str, min_amount: float):
        super().__init__(
            error_code="PROMO_CODE_MIN_AMOUNT",
            message=f"Promo code {code} requires a minimum order amount of {min_amount}",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )

class PromoCodeInvalidError(AppException):
    def __init__(self, code: str):
        super().__init__(
            error_code="PROMO_CODE_INVALID",
            message=f"Promo code '{code}' is explicitly invalid, expired, exhausted or not active",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )

class PromoCodeMinAmountError(AppException):
    def __init__(self, code: str, current_amount: float, required_amount: float):
        super().__init__(
            error_code="PROMO_CODE_MIN_AMOUNT",
            message=f"Order amount {current_amount} is below minimum {required_amount} for promo code '{code}'",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )

class OrderLimitExceededError(AppException):
    def __init__(self, user_id: str):
        super().__init__(
            error_code="ORDER_LIMIT_EXCEEDED",
            message=f"Order creation/update rate limit exceeded for user {user_id}",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )

class OrderOwnershipViolationError(AppException):
    def __init__(self, order_id: str, user_id: str):
        super().__init__(
            error_code="ORDER_OWNERSHIP_VIOLATION",
            message=f"Order {order_id} does not belong to user {user_id}",
            status_code=status.HTTP_403_FORBIDDEN,
        )
