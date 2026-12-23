
from database import SessionLocal
from models import Rider

db = SessionLocal()

try:
    existing_rider = db.query(Rider).filter(
        Rider.user_id == 3
    ).first()

    if existing_rider:
        print("Rider record already exists.")
        print("Rider ID:", existing_rider.id)
    else:
        rider = Rider(
            user_id=3,
            latitude=13.0827,
            longitude=80.2707,
            capacity=2,
            available=True
        )

        db.add(rider)
        db.commit()
        db.refresh(rider)

        print("Rider created successfully!")
        print("Rider ID:", rider.id)

finally:
    db.close()
