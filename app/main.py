"""
Main FastAPI application entrypoint.

This ties all our routers together and initializes the database.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.database import engine, Base
from app.routers import auth, tasks, admin
from app.logger import setup_logging

# ==============================================================================
# Database Initialization (Lifespan Event)
# ==============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifecycle event that runs before the server starts taking requests.
    We use it to configure logging and create our database tables.
    """
    setup_logging()
    print("🚀 Starting up... creating database tables if they don't exist...")
    
    # In a real app, use Alembic for migrations instead of create_all
    Base.metadata.create_all(bind=engine)
    
    yield
    
    print("🛑 Shutting down...")


# ==============================================================================
# App Initialization
# ==============================================================================

app = FastAPI(
    title="IAM Task Manager",
    description="End-to-end IAM learning project using Keycloak and FastAPI",
    version="1.0.0",
    lifespan=lifespan,
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==============================================================================
# Routers
# ==============================================================================

app.include_router(auth.router)
app.include_router(tasks.router)
app.include_router(admin.router)


@app.get("/")
def read_root():
    return {
        "status": "online",
        "message": "Welcome to the IAM Task Manager API!",
        "docs": "/docs",
    }
