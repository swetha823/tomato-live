
import time
import threading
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

            # Stop dispatch if a rider has already accepted.
            if order.rider_id is not None:
                job.status = "DONE"
                job.processed_at = datetime.utcnow()
                db.commit()
                continue

            # Only paid orders can be dispatched.
            if order.payment_status != "PAID":
                continue

            now = datetime.utcnow()

            # Check for an active offer.
            active_offer = db.query(DispatchOffer).filter(
                DispatchOffer.order_id == order.id,
                DispatchOffer.status == "PENDING",
                DispatchOffer.expires_at > now
            ).first()

            if active_offer:
                continue

            # Expire old offers.
            expired_offers = db.query(DispatchOffer).filter(
                DispatchOffer.order_id == order.id,
                DispatchOffer.status == "PENDING",
                DispatchOffer.expires_at <= now
            ).all()

            for offer in expired_offers:
                offer.status = "EXPIRED"

            db.commit()

            # Find and offer the order to the nearest eligible rider.
            result = find_nearest_rider(db, order.id)

            if result:
                print(
                    f"New offer created for order {order.id}: "
                    f"rider {result['rider_id']}"
                )
            else:
                print(
                    f"No eligible rider currently available "
                    f"for order {order.id}."
                )

    except Exception as error:
        db.rollback()
        print("Worker error:", error)

    finally:
        db.close()


def run_worker(stop_event):
    print("Tomato Live Background Dispatch Worker started.")

    while not stop_event.is_set():
        process_dispatch_jobs()
        stop_event.wait(3)


if __name__ == "__main__":
    stop_event = threading.Event()

    try:
        run_worker(stop_event)
    except KeyboardInterrupt:
        stop_event.set()
        print("Dispatch worker stopped.")
