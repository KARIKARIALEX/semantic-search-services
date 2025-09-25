"""Main FastAPI application entry point."""

import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from app.core.config import settings
from app.api.v1.router import api_router
from app.middleware.cors import setup_cors
from app.middleware.error_handlers import setup_error_handlers
from app.services.database import db_manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    print("Starting up RAG system...")
    try:
        await db_manager.connect()
        print("RAG system started successfully!")
    except Exception as e:
        print(f"Failed to start RAG system: {e}")
        raise
    
    yield
    
    # Shutdown
    print("Shutting down RAG system...")
    try:
        await db_manager.disconnect()
        print("RAG system shut down successfully!")
    except Exception as e:
        print(f"Error during shutdown: {e}")


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="FastAPI-based RAG system with MongoDB and OpenAI integration",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json"
    )
    
    # Setup middleware
    setup_cors(app)
    setup_error_handlers(app)
    
    # Include API routes
    app.include_router(api_router)
    
    # Root endpoint
    @app.get("/")
    async def root():
        return RedirectResponse(url="/docs")
    
    return app


# Create the app instance
app = create_app()

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="info"
    )
