
import time
from datetime import datetime

from database import SessionLocal
from models import DispatchJob, DispatchOffer, Order
from dispatch import find_nearest_rider


def process_dispatch_jobs():
    db = SessionLocal()

    try:
        jobs = db.query(DispatchJob).filter(
            DispatchJob.status == "PENDING"
        ).all()

        for job in jobs:
            order = db.query(Order).filter(
                Order.id == job.order_id
            ).first()

            if not order:
                job.status = "FAILED"
                db.commit()
                continue

            # Stop dispatching if a rider has accepted.
            if order.rider_id is not None:
                job.status = "DONE"
                job.processed_at = datetime.utcnow()
                db.commit()
                continue

            # Only paid orders can be dispatched.
            if order.payment_status != "PAID":
                continue

            # Check whether an existing offer is still active.
            active_offer = db.query(DispatchOffer).filter(
                DispatchOffer.order_id == order.id,
                DispatchOffer.status == "PENDING",
                DispatchOffer.expires_at > datetime.utcnow()
            ).first()

            if active_offer:
                continue

            # Expire old offers before finding another rider.
            expired_offers = db.query(DispatchOffer).filter(
                DispatchOffer.order_id == order.id,
                DispatchOffer.status == "PENDING",
                DispatchOffer.expires_at <= datetime.utcnow()
            ).all()

            for offer in expired_offers:
                offer.status = "EXPIRED"

            db.commit()

            # Find the nearest available rider.
            result = find_nearest_rider(db, order.id)

            if result:
                print(
                    f"New offer created for order {order.id}: "
                    f"rider {result['rider_id']}"
                )
            else:
                print(
                    f"No eligible rider currently available for order {order.id}."
                )

    except Exception as error:
        db.rollback()
        print("Worker error:", error)

    finally:
        db.close()


if __name__ == "__main__":
    print("Tomato Live Dispatch Worker started.")

    while True:
        process_dispatch_jobs()
        time.sleep(3)
