
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Order, Restaurant, User, Rider
from auth import get_current_user


router = APIRouter(prefix="/api/orders", tags=["Orders"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class CreateOrderRequest(BaseModel):
    restaurant_id: int
    amount: float = Field(gt=0)


@router.post("")
def create_order(
    data: CreateOrderRequest,
    idempotency_key: str = Header(alias="Idempotency-Key"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    # Only customers can create orders
    if current_user.role != "customer":
        raise HTTPException(
            status_code=403,
            detail="Only customers can create orders."
        )

    # Validate idempotency key
    if not idempotency_key.strip():
        raise HTTPException(
            status_code=400,
            detail="Idempotency-Key cannot be empty."
        )

    # Check whether the restaurant exists
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == data.restaurant_id
    ).first()

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found."
        )

    # Check for an existing order
    existing_order = db.query(Order).filter(
        Order.customer_id == current_user.id,
        Order.idempotency_key == idempotency_key
    ).first()

    if existing_order:
        return {
            "message": "Existing order returned",
            "order_id": existing_order.id,
            "status": existing_order.status
        }

    # Create new order
    new_order = Order(
        customer_id=current_user.id,
        restaurant_id=data.restaurant_id,
        amount=data.amount,
        status="PLACED",
        payment_status="PENDING",
        idempotency_key=idempotency_key
    )

    db.add(new_order)
    db.commit()
    db.refresh(new_order)

    return {
        "message": "Order created successfully",
        "order_id": new_order.id,
        "status": new_order.status,
        "payment_status": new_order.payment_status
    }

@router.get("/{order_id}")
def get_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found."
        )

    # Customers can only view their own orders
    if (
        current_user.role == "customer"
        and order.customer_id != current_user.id
    ):
        raise HTTPException(
            status_code=403,
            detail="You cannot view another customer's order."
        )

    # Restaurants can only view their own restaurant orders
    if current_user.role == "restaurant":
        restaurant = db.query(Restaurant).filter(
            Restaurant.user_id == current_user.id,
            Restaurant.id == order.restaurant_id
        ).first()

        if not restaurant:
            raise HTTPException(
                status_code=403,
                detail="You cannot view this order."
            )

        # Riders can only view their assigned orders
    if current_user.role == "rider":
        rider = db.query(Rider).filter(
            Rider.user_id == current_user.id
        ).first()

        if not rider or order.rider_id != rider.id:
            raise HTTPException(
                status_code=403,
                detail="You cannot view this order."
            )
    return {
        "order_id": order.id,
        "customer_id": order.customer_id,
        "restaurant_id": order.restaurant_id,
        "rider_id": order.rider_id,
        "amount": order.amount,
        "status": order.status,
        "payment_status": order.payment_status
    }
from pydantic import BaseModel

class UpdateOrderStatusRequest(BaseModel):
    status: str


@router.post("/{order_id}/status")
def update_order_status(
    order_id: int,
    data: UpdateOrderStatusRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found."
        )

    transitions = {
        "PLACED": ["ACCEPTED"],
        "ACCEPTED": ["READY"],
        "READY": ["PICKED_UP"],
        "PICKED_UP": ["DELIVERED"]
    }

    allowed_roles = {
        "ACCEPTED": "restaurant",
        "READY": "restaurant",
        "PICKED_UP": "rider",
        "DELIVERED": "rider"
    }

    required_role = allowed_roles.get(data.status)

    if required_role is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid target status."
        )

    if current_user.role != required_role:
        raise HTTPException(
            status_code=403,
            detail="Your role cannot perform this status update."
        )

    if data.status not in transitions.get(order.status, []):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot move order from {order.status} to {data.status}."
        )

    if data.status == "ACCEPTED" and order.payment_status != "PAID":
        raise HTTPException(
            status_code=400,
            detail="Order cannot be accepted before payment succeeds."
        )

    order.status = data.status

    db.commit()
    db.refresh(order)

    return {
        "message": "Order status updated successfully",
        "order_id": order.id,
        "status": order.status
    }

