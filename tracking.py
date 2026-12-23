
import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from database import SessionLocal
from models import Order, Rider, User
from auth import get_current_user


router = APIRouter(
    prefix="/api/orders",
    tags=["Live Tracking"]
)


@router.get("/{order_id}/track")
async def track_order(
    order_id: int,
    current_user: User = Depends(get_current_user)
):
    db = SessionLocal()

    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    if not order:
        db.close()
        raise HTTPException(
            status_code=404,
            detail="Order not found."
        )

    # Check who is allowed to track this order.
    allowed = False

    if current_user.role == "admin":
        allowed = True

    elif current_user.role == "customer":
        allowed = order.customer_id == current_user.id

    elif current_user.role == "restaurant":
        from models import Restaurant

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == order.restaurant_id,
            Restaurant.user_id == current_user.id
        ).first()

        allowed = restaurant is not None

    elif current_user.role == "rider":
        rider = db.query(Rider).filter(
            Rider.user_id == current_user.id
        ).first()

        allowed = (
            rider is not None
            and order.rider_id == rider.id
        )

    db.close()

    if not allowed:
        raise HTTPException(
            status_code=403,
            detail="You cannot track this order."
        )

    async def event_stream():
        while True:
            db = SessionLocal()

            try:
                order = db.query(Order).filter(
                    Order.id == order_id
                ).first()

                if not order:
                    break

                rider_data = None

                if order.rider_id is not None:
                    rider = db.query(Rider).filter(
                        Rider.id == order.rider_id
                    ).first()

                    if rider:
                        rider_data = {
                            "rider_id": rider.id,
                            "latitude": rider.latitude,
                            "longitude": rider.longitude,
                            "last_seen": (
                                rider.last_seen.isoformat()
                                if rider.last_seen else None
                            )
                        }

                event = {
                    "order_id": order.id,
                    "status": order.status,
                    "payment_status": order.payment_status,
                    "rider": rider_data
                }

                yield f"data: {json.dumps(event)}\n\n"

                if order.status == "DELIVERED":
                    break

            finally:
                db.close()

            await asyncio.sleep(2)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )
