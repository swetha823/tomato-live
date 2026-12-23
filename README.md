# Tomato Live – Food Order Dispatch and Live Tracking Backend

## Project Overview
Tomato Live is a backend system for food ordering, automatic rider assignment, payment verification, and live order tracking.

## Technology Stack
- Python
- FastAPI
- SQLAlchemy
- SQLite
- JWT Authentication
- Server-Sent Events (SSE)
- Pytest

## Features
- Customer, restaurant, rider, and admin role-based authentication.
- Food order creation with idempotency support.
- Order status management.
- HMAC-SHA256 payment webhook verification.
- Automatic nearest-rider dispatch.
- 30-second delivery offer timeout and reassignment.
- Rider location updates and online status detection.
- Live order tracking using SSE.
- ETA calculation using geographical distance.
- Database-grounded AI customer support.
- Evaluation actor creation endpoint controlled by an environment flag.
- Interactive API documentation through Swagger.

## Run Locally

### 1. Create and activate virtual environment
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 2. Install dependencies
```powershell
python -m pip install fastapi uvicorn sqlalchemy psycopg2-binary PyJWT "pwdlib[argon2]"
```

### 3. Start the API server
```powershell
python -m uvicorn main:app --reload
```

### 4. Start the dispatch worker in another terminal
```powershell
python dispatch_worker.py
```

### 5. Open API documentation
http://127.0.0.1:8000/docs

## Evaluation Endpoint
Set `ENABLE_EVAL_ENDPOINT=true` to enable:

`POST /api/eval/actors`

Disable it for normal local operation when evaluation is not running.

## Payment Webhook
The webhook endpoint is:

`POST /api/payments/webhook`

It verifies signed payment events using HMAC-SHA256.

## Project Status
Core backend modules have been implemented. Integration testing, deployment, and final documentation are in progress.

## AI Usage Disclosure
AI assistance was used for coding guidance, debugging, implementation support, and documentation preparation. The project logic and implementation should be reviewed and tested before deployment.