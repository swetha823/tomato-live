
import json
import urllib.request

BASE_URL = "http://127.0.0.1:8000"

# Login as customer
login_data = {
    "email": "customer1@example.com",
    "password": "Tomato123"
}

request = urllib.request.Request(
    BASE_URL + "/api/auth/login",
    data=json.dumps(login_data).encode(),
    headers={"Content-Type": "application/json"},
    method="POST"
)

with urllib.request.urlopen(request, timeout=10) as response:
    token = json.loads(response.read())["access_token"]

print("Login successful!")
print("Connecting to live tracking...")

# Connect to order 2 tracking
track_request = urllib.request.Request(
    BASE_URL + "/api/orders/2/track",
    headers={"Authorization": "Bearer " + token}
)

with urllib.request.urlopen(track_request, timeout=10) as response:
    for line in response:
        if line.startswith(b"data:"):
            print("LIVE TRACKING EVENT:")
            print(line.decode().strip())
            break

print("Tracking test completed!")
