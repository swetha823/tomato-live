
import os
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import SessionLocal
from models import User, Rider, Restaurant
from auth import password_hash, create_access_token


router = APIRouter(
    prefix="/api/eval",
    tags=["Evaluation"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class NearLocation(BaseModel):
    lat: float
    lng: float


class ActorsRequest(BaseModel):
    riders: int = Field(ge=0, le=100)
    restaurants: int = Field(ge=0, le=100)
    customers: int = Field(ge=0, le=100)
    near: NearLocation
    rider_capacity: int = Field(default=2, ge=1)


@router.post("/actors")
def create_test_actors(
    data: ActorsRequest,
    db: Session = Depends(get_db)
):
    if os.getenv("ENABLE_EVAL_ENDPOINT", "false").lower() != "true":
        raise HTTPException(
            status_code=403,
            detail="Evaluation endpoint is disabled."
        )

    location_lat = data.near.lat
    location_lng = data.near.lng

    password = "EvalTest123"

    riders = []
    restaurants = []
    customers = []

    try:
        # Create test riders
        for _ in range(data.riders):
            user = User(
                name="Evaluation Rider",
                email=f"eval_rider_{uuid.uuid4().hex}@test.com",
                password=password_hash.hash(password),
                role="rider"
            )
            db.add(user)
            db.flush()

            rider = Rider(
                user_id=user.id,
                latitude=location_lat,
                longitude=location_lng,
                capacity=data.rider_capacity,
                available=True
            )
            db.add(rider)
            db.flush()

            riders.append({
                "id": rider.id,
                "token": create_access_token(user.id, user.role),
                "capacity": rider.capacity
            })

        # Create test restaurants
        for _ in range(data.restaurants):
            user = User(
                name="Evaluation Restaurant",
                email=f"eval_restaurant_{uuid.uuid4().hex}@test.com",
                password=password_hash.hash(password),
                role="restaurant"
            )
            db.add(user)
            db.flush()

            restaurant = Restaurant(
                user_id=user.id,
                name="Evaluation Restaurant",
                latitude=location_lat,
                longitude=location_lng
            )
            db.add(restaurant)
            db.flush()

            restaurants.append({
                "id": restaurant.id,
                "token": create_access_token(user.id, user.role)
            })

        # Create test customers
        for _ in range(data.customers):
            user = User(
                name="Evaluation Customer",
                email=f"eval_customer_{uuid.uuid4().hex}@test.com",
                password=password_hash.hash(password),
                role="customer"
            )
            db.add(user)
            db.flush()

            customers.append({
                "id": user.id,
                "token": create_access_token(user.id, user.role)
            })

        db.commit()

        return {
            "riders": riders,
            "restaurants": restaurants,
            "customers": customers
        }

    except Exception:
        db.rollback()
        raise
