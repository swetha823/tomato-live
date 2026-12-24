# Tomato Live – Food Order Dispatch and Live Tracking Backend

## Project Overview

Tomato Live is a backend system for food ordering, payment verification, automatic rider assignment, and live order tracking.

It is built using FastAPI and SQLAlchemy, with a background dispatch worker that processes paid orders and assigns eligible delivery riders.

## Technology Stack

- Python
- FastAPI
- SQLAlchemy
- SQLite (local development)
- PostgreSQL (deployment)
- JWT Authentication
- HMAC-SHA256 Payment Verification
- Server-Sent Events (SSE)
- Pytest

## Features

- Role-based authentication for customers, restaurants, riders, and admins.
- Food order creation with idempotency support.
- Order status management and validation.
- HMAC-SHA256 payment webhook signature verification.
- Automatic nearest-eligible-rider dispatch.
- 30-second rider offer expiration and dispatch retry.
- Rider location updates and 60-second inactivity detection.
- Live order tracking using Server-Sent Events (SSE).
- ETA calculation using geographical distance.
- Database-grounded, rule-based AI customer support.
- Evaluation actor creation endpoint controlled by an environment variable.
- Interactive API documentation through Swagger UI.

## Project Architecture

The application is organised into separate modules:

- `main.py` – FastAPI application and router registration.
- `database.py` – Database connection and session management.
- `models.py` – SQLAlchemy database models.
- `auth.py` – Authentication and role-based access control.
- `orders.py` – Order creation and status management.
- `riders.py` – Rider location updates and offer acceptance.
- `payments.py` – Payment webhook verification.
- `dispatch.py` – Rider eligibility and distance calculation.
- `dispatch_worker.py` – Background dispatch job processing.
- `tracking.py` – Live order tracking using SSE.
- `eta.py` – Distance and ETA calculation.
- `ai_support.py` – Database-grounded customer support.
- `eval_api.py` – Evaluation actor creation endpoint.

## Run Locally

### 1. Clone the repository

```bash
git clone https://github.com/swetha823/tomato-live.git
cd tomato-live
```

### 2. Create and activate a virtual environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install -r requirements.txt
python -m pip install pytest
```

### 4. Configure environment variables

Configure the required environment variables before running the application.

- `JWT_SECRET_KEY` – Secret used for JWT authentication.
- `PAYMENT_WEBHOOK_SECRET` – Secret used to verify payment webhook signatures.
- `DATABASE_URL` – Database connection URL. SQLite is used as the local fallback.
- `ENABLE_EVAL_ENDPOINT` – Set to `true` to enable the evaluation endpoint.

Never commit real secrets or database credentials to GitHub.

### 5. Start the API server

```powershell
python -m uvicorn main:app --reload
```

The FastAPI application starts the background dispatch worker through its application lifespan.

### 6. Open API documentation

http://127.0.0.1:8000/docs

## Important API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/orders` | Create an order |
| GET | `/api/orders/{id}` | Retrieve order details |
| POST | `/api/orders/{id}/status` | Update order status |
| POST | `/api/riders/{id}/location` | Update rider location |
| GET | `/api/riders/{id}/offers` | Retrieve rider offers |
| POST | `/api/riders/{id}/offers/{offerId}/accept` | Accept a delivery offer |
| GET | `/api/orders/{id}/track` | Stream live order updates |
| POST | `/api/payments/webhook` | Verify payment events |
| POST | `/api/eval/actors` | Create evaluation actors |

## Payment Webhook

Endpoint:

`POST /api/payments/webhook`

The webhook verifies payment events using HMAC-SHA256 signatures before marking an order as paid and creating a dispatch job.

Configure the payment webhook secret through the environment. Do not expose it in source code.

## Evaluation Endpoint

Set:

`ENABLE_EVAL_ENDPOINT=true`

This enables:

`POST /api/eval/actors`

The endpoint creates test customers, restaurants, and riders for evaluation.

## Automated Tests

Run the automated tests using:

```powershell
python -m pytest -v
```

The current test suite covers:

- Home page availability.
- Health endpoint.
- OpenAPI documentation.
- Order authentication.
- Rider offer authentication.

## Deployment

The application is deployed using Render.

- Backend URL: https://tomato-live-wrpk.onrender.com
- API documentation: https://tomato-live-wrpk.onrender.com/docs
- Health endpoint: https://tomato-live-wrpk.onrender.com/health

PostgreSQL is used for the deployed database.

## Project Status

- Core backend modules implemented.
- Background dispatch worker integrated.
- Payment verification implemented.
- SSE tracking implemented.
- Backend deployed on Render.
- Five automated API tests passing.

## AI Usage Disclosure

AI assistance was used for coding guidance, debugging, implementation support, and documentation preparation. The project implementation and its behaviour should be reviewed and tested before production use.