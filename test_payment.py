
import json
import time
import hmac
import hashlib
import urllib.request
import urllib.error
import os

# Use the same secret as payments.py
secret = os.getenv(
    "PAYMENT_WEBHOOK_SECRET",
    "whsec_aiopen_r2_test"
)


# Payment details for Order 2
payload = {
    "id": "pay_test_002",
    "type": "payment.succeeded",
    "data": {
        "order_id": 2,
        "amount": 300
    }
}


# Create the exact JSON body
raw_body = json.dumps(payload, separators=(",", ":")).encode()

# Generate timestamp and HMAC signature
timestamp = str(int(time.time()))
signed_payload = timestamp.encode() + b"." + raw_body

signature = hmac.new(
    secret.encode(),
    signed_payload,
    hashlib.sha256
).hexdigest()

# Send the webhook request
request = urllib.request.Request(
    "http://127.0.0.1:8000/api/payments/webhook",
    data=raw_body,
    headers={
        "Content-Type": "application/json",
        "X-Signature": f"t={timestamp},v1={signature}"
    },
    method="POST"
)

try:
    with urllib.request.urlopen(request) as response:
        print("Status:", response.status)
        print("Response:", response.read().decode())

except urllib.error.HTTPError as error:
    print("Error:", error.code)
    print(error.read().decode())
