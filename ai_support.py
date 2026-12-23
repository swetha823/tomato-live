

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Order, Rider, Restaurant, User
from eta import calculate_distance, calculate_eta
from auth import get_current_user


router = APIRouter(
    prefix="/api/ai",
    tags=["AI Customer Support"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class SupportRequest(BaseModel):
    order_id: int
    question: str


@router.post("/support")
def customer_support(
    request: SupportRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == request.order_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found."
        )

    if current_user.role == "customer":
        if order.customer_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You cannot access this order."
            )

    question = request.question.lower()

    rider_data = None
    eta_data = None

    if order.rider_id is not None:
        rider = db.query(Rider).filter(
            Rider.id == order.rider_id
        ).first()

        if rider:
            rider_data = {
                "rider_id": rider.id,
                "latitude": rider.latitude,
                "longitude": rider.longitude
            }

            restaurant = db.query(Restaurant).filter(
                Restaurant.id == order.restaurant_id
            ).first()

            if restaurant and order.status in ["ACCEPTED", "READY"]:
                distance = calculate_distance(
                    rider.latitude,
                    rider.longitude,
                    restaurant.latitude,
                    restaurant.longitude
                )

                eta_data = {
                    "distance_km": round(distance, 2),
                    "estimated_pickup_minutes": calculate_eta(distance)
                }

    if "where" in question or "status" in question:
        answer = (
            f"Your order is currently {order.status}. "
            f"Payment status: {order.payment_status}."
        )

        if rider_data:
            answer += (
                f" Your rider ID is {rider_data['rider_id']}."
            )
        else:
            answer += " A rider has not been assigned yet."

    elif "late" in question or "delay" in question:
        if order.status == "DELIVERED":
            answer = "Your order has already been delivered."

        elif order.status == "PLACED":
            answer = (
                "Your order is placed. "
                "It is waiting for rider assignment."
            )

        elif order.status == "ACCEPTED":
            answer = (
                "A rider has accepted your order. "
                "The restaurant has not marked it READY yet."
            )

        elif order.status == "READY":
            answer = (
                "Your order is ready and waiting for rider pickup."
            )

        elif order.status == "PICKED_UP":
            answer = (
                "Your rider has picked up the order. "
                "Delivery is still in progress."
            )

        else:
            answer = f"Current order status: {order.status}."

    else:
        answer = (
            "I can help you check where your order is "
            "or understand a delivery delay."
        )

    return {
        "order_id": order.id,
        "question": request.question,
        "answer": answer,
        "order_status": order.status,
        "rider": rider_data,
        "eta": eta_data
    }
