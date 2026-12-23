# Tomato Live – System Architecture

## 1. Architecture Overview

Tomato Live uses a modular backend architecture built with FastAPI and SQLAlchemy.

```mermaid
flowchart TD
    C[Customer] --> API[FastAPI Backend]
    R[Restaurant] --> API
    D[Rider] --> API

    API --> AUTH[JWT Authentication]
    API --> DB[(SQLite Database)]

    API --> ORD[Order Management]
    ORD --> DB
    ORD --> JOB[Dispatch Job Queue]

    JOB --> WORKER[Background Dispatch Worker]
    WORKER --> RIDER[Nearest Available Rider]
    RIDER --> DB

    API --> PAY[Payment Webhook]
    PAY --> DB

    API --> SSE[Live Tracking - SSE]
    SSE --> DB

    API --> AI[AI Customer Support]
    AI --> DB
```

## 2. Main Modules

| Module | Responsibility |
|---|---|
| main.py | FastAPI application and router registration |
| auth.py | JWT authentication and role management |
| models.py | Database models |
| database.py | Database connection |
| orders.py | Order creation and status updates |
| payments.py | Signed payment webhook verification |
| dispatch.py | Distance calculation and rider selection |
| dispatch_worker.py | Background dispatch processing |
| riders.py | Rider location, offers and acceptance |
| tracking.py | Server-Sent Events tracking |
| eta.py | Distance and ETA calculation |
| ai_support.py | Database-grounded customer support |
| eval_api.py | Evaluation test actor creation |

## 3. Order Processing Flow

1. Customer creates an order.
2. Order is initially marked as payment pending.
3. Payment webhook verifies the payment signature.
4. Successful payment creates a dispatch job.
5. Background worker searches for an eligible rider.
6. Rider receives a time-limited offer.
7. Expired offers are reassigned to another eligible rider.
8. Accepted rider proceeds through the delivery status flow.
9. Customer can monitor the order through SSE tracking.

## 4. Order Status Lifecycle

PLACED → ACCEPTED → READY → PICKED_UP → DELIVERED

## 5. Technology Stack

- Python
- FastAPI
- SQLAlchemy
- SQLite for local development
- JWT authentication
- HMAC-SHA256 payment verification
- Server-Sent Events
- Background dispatch worker

## 6. Engineering Trade-offs and Limitations

- SQLite is used for local development. PostgreSQL is recommended for production workloads.
- The dispatch worker uses database-backed jobs rather than an external message broker.
- Rider proximity is calculated using geographical distance calculations.
- Customer support currently uses database-grounded rules rather than a generative AI model.
- Production concurrency and distributed worker safety require additional database locking and transaction testing.

## 7. Security

- Password hashing
- JWT-based authentication
- Role-based access control
- Signed payment webhook verification
- Evaluation endpoint controlled through an environment variable