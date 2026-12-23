
import time
import json
import hmac
import hashlib
import urllib.request
import urllib.error

secret = "whsec_aiopen_r2_test"
timestamp = str(int(time.time()))

payload = {
    "id": "valid_signature_order_3",
    "type": "payment.succeeded",
    "data": {
        "order_id": 3,
        "amount": 350
    }
}

raw_body = json.dumps(payload, separators=(",", ":")).encode()

signed_payload = timestamp.encode() + b"." + raw_body

signature = hmac.new(
    secret.encode(),
    signed_payload,
    hashlib.sha256
).hexdigest()

headers = {
    "Content-Type": "application/json",
    "X-Signature": f"t={timestamp},v1={signature}"
}

request = urllib.request.Request(
    "http://127.0.0.1:8000/api/payments/webhook",
    data=raw_body,
    headers=headers,
    method="POST"
)

try:
    with urllib.request.urlopen(request) as response:
        print("HTTP Status:", response.status)
        print(response.read().decode())
except urllib.error.HTTPError as error:
    print("HTTP Status:", error.code)
    print(error.read().decode())
