


import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends
from sqlalchemy import inspect

from database import Base, engine
import models

from auth import router as auth_router
from auth import get_current_user
from models import User

from orders import router as orders_router
from riders import router as riders_router
from payments import router as payments_router
from tracking import router as tracking_router
from ai_support import router as ai_support_router
from eval_api import router as eval_router

from dispatch_worker import run_worker


# Background dispatch worker settings
worker_stop_event = threading.Event()
worker_thread = None


# Start and stop the dispatch worker with FastAPI
@asynccontextmanager
async def lifespan(app: FastAPI):
    global worker_thread

    worker_stop_event.clear()

    worker_thread = threading.Thread(
        target=run_worker,
        args=(worker_stop_event,),
        daemon=True
    )

    worker_thread.start()

    yield

    worker_stop_event.set()

    if worker_thread:
        worker_thread.join(timeout=5)


# Create FastAPI application
app = FastAPI(
    title="Tomato Live",
    description="Food Order Dispatch and Live Tracking Backend",
    version="1.0.0",
    lifespan=lifespan
)


# Create database tables
Base.metadata.create_all(bind=engine)


# Connect API routers
app.include_router(auth_router)
app.include_router(orders_router)
app.include_router(riders_router)
app.include_router(payments_router)
app.include_router(tracking_router)
app.include_router(ai_support_router)
app.include_router(eval_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to Tomato Live Backend",
        "status": "Running successfully"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy"
    }


@app.get("/database-status")
def database_status():
    inspector = inspect(engine)

    return {
        "database": "connected",
        "tables": inspector.get_table_names()
    }


@app.get("/api/auth/me", tags=["Authentication"])
def get_my_profile(current_user: User = Depends(get_current_user)):
    return {
        "user_id": current_user.id,
        "name": current_user.name,
        "email": current_user.email,
        "role": current_user.role
    }
