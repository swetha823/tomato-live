
import math
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from models import Order, Rider, Restaurant, DispatchOffer


def calculate_distance(lat1, lon1, lat2, lon2):
    radius = 6371

    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)
    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return radius * c


def find_nearest_rider(db: Session, order_id: int):

    order = db.query(Order).filter(Order.id == order_id).first()

    if not order:
        print(f"DEBUG: Order {order_id} not found.")
        return None

    if order.payment_status != "PAID":
        print(f"DEBUG: Order {order_id} is not paid.")
        return None

    if order.rider_id is not None:
        print(f"DEBUG: Order {order_id} already has a rider.")
        return None

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == order.restaurant_id
    ).first()

    if not restaurant:
        print(f"DEBUG: Restaurant {order.restaurant_id} not found.")
        return None

    if restaurant.latitude is None or restaurant.longitude is None:
        print(f"DEBUG: Restaurant {restaurant.id} has no coordinates.")
        return None

    now = datetime.utcnow()
    cutoff_time = now - timedelta(seconds=60)

    active_offer = db.query(DispatchOffer).filter(
        DispatchOffer.order_id == order_id,
        DispatchOffer.status == "PENDING",
        DispatchOffer.expires_at > now
    ).first()

    if active_offer:
        print(f"DEBUG: Order {order_id} already has an active offer.")
        return None

    riders = db.query(Rider).filter(
        Rider.available.is_(True),
        Rider.last_seen >= cutoff_time
    ).all()

    print(
        f"DEBUG: Order {order_id}, restaurant {restaurant.id}, "
        f"recently active riders: {len(riders)}"
    )

    previous_offers = db.query(DispatchOffer.rider_id).filter(
        DispatchOffer.order_id == order_id
    ).all()

    already_offered = {item[0] for item in previous_offers}

    eligible_riders = []

    for rider in riders:

        if rider.id in already_offered:
            print(f"DEBUG: Rider {rider.id} already received an offer.")
            continue

        if rider.latitude is None or rider.longitude is None:
            print(f"DEBUG: Rider {rider.id} has no location.")
            continue

        active_orders = db.query(Order).filter(
            Order.rider_id == rider.id,
            Order.status.in_(["ACCEPTED", "READY", "PICKED_UP"])
        ).count()

        if active_orders >= rider.capacity:
            print(f"DEBUG: Rider {rider.id} has no free capacity.")
            continue

        distance = calculate_distance(
            restaurant.latitude,
            restaurant.longitude,
            rider.latitude,
            rider.longitude
        )

        print(
            f"DEBUG: Rider {rider.id} is {distance:.2f} km "
            f"from restaurant {restaurant.id}."
        )

        if distance <= 5:
            eligible_riders.append((distance, rider))
        else:
            print(f"DEBUG: Rider {rider.id} is outside 5 km radius.")

    if not eligible_riders:
        print(f"DEBUG: No eligible riders found for order {order_id}.")
        return None

    eligible_riders.sort(key=lambda item: item[0])

    nearest_distance, nearest_rider = eligible_riders[0]

    offer = DispatchOffer(
        order_id=order.id,
        rider_id=nearest_rider.id,
        status="PENDING",
        expires_at=now + timedelta(seconds=30)
    )

    db.add(offer)
    db.commit()
    db.refresh(offer)

    return {
        "offer_id": offer.id,
        "order_id": order.id,
        "rider_id": nearest_rider.id,
        "distance_km": round(nearest_distance, 2),
        "expires_in_seconds": 30
    }
