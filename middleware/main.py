"""
GoldSilver AI Middleware
FastAPI application with LLM integration for market intelligence
"""

from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
import uvicorn
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import init_db, get_vector_db
from app.api.v1.router import api_router
from app.core.scheduler import start_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    # Initialize databases
    await init_db()
    
    # Start background scheduler for price analysis
    scheduler = start_scheduler()
    
    yield
    
    # Cleanup
    scheduler.shutdown()


app = FastAPI(
    title="GoldSilver AI Middleware",
    description="LLM-powered market intelligence for digital gold & silver trading",
    version="1.0.0",
    lifespan=lifespan
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Routes
app.include_router(api_router, prefix="/api/v1")


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "ai-middleware"}


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8001,
        reload=settings.DEBUG,
        workers=4 if not settings.DEBUG else 1
    )
