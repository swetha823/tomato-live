
import json
import time
import urllib.request

BASE = "http://127.0.0.1:8000"

def request(method, path, token, data=None):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(
        BASE + path,
        data=body,
        method=method,
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json"
        }
    )
    with urllib.request.urlopen(req, timeout=10) as response:
        return json.loads(response.read())

# Login as rider
login = request(
    "POST", "/api/auth/login", "",
    {"email": "rider1@example.com", "password": "Rider12345"}
)
token = login["access_token"]
print("Rider login successful!")

# Refresh rider location
request(
    "POST", "/api/riders/1/location", token,
    {"latitude": 13.0827, "longitude": 80.2707}
)
print("Rider location updated!")

# Wait for a fresh offer and accept it immediately
deadline = time.time() + 25

while time.time() < deadline:
    result = request("GET", "/api/riders/1/offers", token)

    for offer in result["offers"]:
        if offer["order_id"] == 2:
            print("Offer found:", offer)

            accepted = request(
                "POST",
                f"/api/riders/1/offers/{offer['offer_id']}/accept",
                token
            )
            print("ACCEPTANCE RESULT:", accepted)
            raise SystemExit

    time.sleep(1)

print("No active offer received within 25 seconds.")
