import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import Numeric, String, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.product import Base

if TYPE_CHECKING:
    from app.models.extended import OrderItem

class Order(Base):
    __tablename__ = "orders"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        SQLEnum(
            "CREATED",
            "PAYMENT_PENDING",
            "PAID",
            "SHIPPED",
            "COMPLETED",
            "CANCELED",
            name="order_status"
        ),
        nullable=False,
        default="CREATED",
    )
    promo_code_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    total_amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    discount_amount: Mapped[float] = mapped_column(
        Numeric(12, 2), nullable=False, default=0.0
    )
    created_at: Mapped[datetime] = mapped_column(
        nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )
