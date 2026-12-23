
from database import SessionLocal
from dispatch import find_nearest_rider

db = SessionLocal()

try:
    result = find_nearest_rider(db, order_id=1)

    if result:
        print("Dispatch offer created successfully!")
        print(result)
    else:
        print("No eligible rider found.")

finally:
    db.close()
