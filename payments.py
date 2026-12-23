import time
import os
import json
import hmac
import hashlib

from fastapi import APIRouter, Request, Header, HTTPException, Depends
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Order, Payment,DispatchJob

router = APIRouter(
    prefix="/api/payments",
    tags=["Payments"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/webhook")
async def payment_webhook(
    request: Request,
    x_signature: str = Header(..., alias="X-Signature"),
    db: Session = Depends(get_db)
):
    # Read the exact original request body.
    raw_body = await request.body()

    # Get the timestamp and signature from the header.
    try:
        parts = dict(
            item.split("=", 1)
            for item in x_signature.split(",")
        )
        timestamp = parts["t"]
        received_signature = parts["v1"]
    except (ValueError, KeyError):
        raise HTTPException(
            status_code=400,
            detail="Invalid signature header."
        )

    # Reject old or future payment requests.
    try:
        timestamp_value = int(timestamp)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid signature timestamp."
        )

    if abs(time.time() - timestamp_value) > 300:
        raise HTTPException(
            status_code=401,
            detail="Payment signature has expired."
        )
    # Verify the HMAC signature.
    secret = os.getenv(
        "PAYMENT_WEBHOOK_SECRET",
        "whsec_aiopen_r2_test"
    )

    signed_payload = timestamp.encode() + b"." + raw_body

    expected_signature = hmac.new(
        secret.encode(),
        signed_payload,
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(
        expected_signature,
        received_signature
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid payment signature."
        )

    # Read the payment information.
    try:
        payload = json.loads(raw_body)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Invalid JSON body."
        )

    if payload.get("type") != "payment.succeeded":
        raise HTTPException(
            status_code=400,
            detail="Unsupported payment event."
        )

    payment_data = payload.get("data", {})
    payment_id = payload.get("id")
    order_id = payment_data.get("order_id")
    amount = payment_data.get("amount")

    if not payment_id or order_id is None or amount is None:
        raise HTTPException(
            status_code=400,
            detail="Missing payment information."
        )

    try:
        amount = float(amount)
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid payment amount."
        )

    # Check whether this payment event was already processed.
    existing_payment = db.query(Payment).filter(
        Payment.payment_reference == payment_id
    ).first()

    if existing_payment:
        if existing_payment.order_id != order_id:
            raise HTTPException(
                status_code=409,
                detail="Payment reference belongs to another order."
            )

        return {
            "message": "Payment already processed.",
            "payment_status": existing_payment.status
        }

    # Find the corresponding order.
    order = db.query(Order).filter(
        Order.id == order_id
    ).with_for_update().first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found."
        )

    if abs(order.amount - amount) > 0.01:
        raise HTTPException(
            status_code=400,
            detail="Payment amount does not match order amount."
        )

    if order.payment_status == "PAID":
        raise HTTPException(
            status_code=409,
            detail="Order already has a successful payment."
        )

    # Save the successful payment.
    payment = Payment(
        order_id=order.id,
        payment_reference=payment_id,
        amount=amount,
        status="PAID"
    )

    
    order.payment_status = "PAID"

    dispatch_job = DispatchJob(
        order_id=order.id,
        status="PENDING"
    )

    db.add(payment)
    db.add(dispatch_job)
    db.commit()

    return {
        "message": "Payment verified successfully.",
        "order_id": order.id,
        "payment_status": order.payment_status
    }
