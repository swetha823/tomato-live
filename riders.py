
from datetime import datetime,timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Rider, RiderLocation, User
from auth import get_current_user
from models import DispatchOffer, Order


router = APIRouter(
    prefix="/api/riders",
    tags=["Riders"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class LocationRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


@router.post("/{rider_id}/location")
def update_rider_location(
    rider_id: int,
    data: LocationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != "rider":
        raise HTTPException(
            status_code=403,
            detail="Only riders can update their location."
        )

    rider = db.query(Rider).filter(
        Rider.id == rider_id,
        Rider.user_id == current_user.id
    ).first()

    if not rider:
        raise HTTPException(
            status_code=404,
            detail="Rider not found."
        )

    # Update the rider's latest location.
    rider.latitude = data.latitude
    rider.longitude = data.longitude
    rider.last_seen = datetime.utcnow()

    # Save location history.
    location = RiderLocation(
        rider_id=rider.id,
        latitude=data.latitude,
        longitude=data.longitude,
        recorded_at=datetime.utcnow()
    )

    db.add(location)
    db.commit()

    return {
        "message": "Rider location updated successfully.",
        "rider_id": rider.id,
        "latitude": rider.latitude,
        "longitude": rider.longitude
    }

def get_online_riders(db: Session):
    cutoff_time = datetime.utcnow() - timedelta(seconds=60)

    online_riders = db.query(Rider).filter(
        Rider.available == True,
        Rider.last_seen >= cutoff_time
    ).all()

    return online_riders

@router.get("/{rider_id}/offers")
def get_rider_offers(
    rider_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != "rider":
        raise HTTPException(
            status_code=403,
            detail="Only riders can view delivery offers."
        )

    rider = db.query(Rider).filter(
        Rider.id == rider_id,
        Rider.user_id == current_user.id
    ).first()

    if not rider:
        raise HTTPException(
            status_code=404,
            detail="Rider not found."
        )

    now = datetime.utcnow()

    offers = db.query(DispatchOffer).filter(
        DispatchOffer.rider_id == rider_id,
        DispatchOffer.status == "PENDING",
        DispatchOffer.expires_at > now
    ).all()

    return {
        "offers": [
            {
                "offer_id": offer.id,
                "order_id": offer.order_id
            }
            for offer in offers
        ]
    }

@router.post("/{rider_id}/offers/{offer_id}/accept")
def accept_delivery_offer(
    rider_id: int,
    offer_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != "rider":
        raise HTTPException(
            status_code=403,
            detail="Only riders can accept delivery offers."
        )

    rider = db.query(Rider).filter(
        Rider.id == rider_id,
        Rider.user_id == current_user.id
    ).first()

    if not rider:
        raise HTTPException(
            status_code=404,
            detail="Rider not found."
        )

    offer = db.query(DispatchOffer).filter(
        DispatchOffer.id == offer_id,
        DispatchOffer.rider_id == rider_id
    ).first()

    if not offer:
        raise HTTPException(
            status_code=404,
            detail="Delivery offer not found."
        )

    if offer.status != "PENDING":
        raise HTTPException(
            status_code=409,
            detail="This offer is no longer pending."
        )

    if offer.expires_at <= datetime.utcnow():
        offer.status = "EXPIRED"
        db.commit()
        raise HTTPException(
            status_code=410,
            detail="This delivery offer has expired."
        )

    order = db.query(Order).filter(
        Order.id == offer.order_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found."
        )

    if order.payment_status != "PAID":
        raise HTTPException(
            status_code=400,
            detail="Order payment is not completed."
        )

    if order.rider_id is not None:
        raise HTTPException(
            status_code=409,
            detail="Another rider has already been assigned."
        )

    active_orders = db.query(Order).filter(
        Order.rider_id == rider.id,
        Order.status.in_([
            "ACCEPTED",
            "READY",
            "PICKED_UP"
        ])
    ).count()

    if active_orders >= rider.capacity:
        raise HTTPException(
            status_code=409,
            detail="Rider capacity is full."
        )

    order.rider_id = rider.id
    order.status = "ACCEPTED"
    offer.status = "ACCEPTED"

    db.commit()



    return {
        "message": "Delivery offer accepted successfully.",
        "offer_id": offer.id,
        "order_id": order.id,
        "rider_id": rider.id,
        "order_status": order.status
    }

