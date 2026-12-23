
from database import SessionLocal
from models import User, Restaurant
from pwdlib import PasswordHash

db = SessionLocal()
password_hash = PasswordHash.recommended()

try:
    email = "restaurant1@example.com"

    user = db.query(User).filter(User.email == email).first()

    if not user:
        user = User(
            name="Test Restaurant",
            email=email,
            password=password_hash.hash("Restaurant123"),
            role="restaurant"
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    restaurant = db.query(Restaurant).filter(
        Restaurant.user_id == user.id
    ).first()

    if not restaurant:
        restaurant = Restaurant(
            user_id=user.id,
            name="Tomato Test Restaurant",
            latitude=13.0827,
            longitude=80.2707
        )
        db.add(restaurant)
        db.commit()
        db.refresh(restaurant)

    print("Restaurant created successfully!")
    print("Restaurant ID:", restaurant.id)

finally:
    db.close()
