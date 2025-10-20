"""Main FastAPI application entry point."""

import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.security import OAuth2PasswordBearer
import os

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
    
    # Check required environment variables
    if not settings.mongodb_url:
        print("WARNING: MONGODB_URL not set. Database features will be disabled.")
    if not settings.openai_api_key:
        print("WARNING: OPENAI_API_KEY not set. AI features will be disabled.")
    
    # Only connect to database if URL is provided
    if settings.mongodb_url:
        try:
            await db_manager.connect()
            print("RAG system started successfully!")
        except Exception as e:
            print(f"Failed to connect to database: {e}")
            print("Continuing without database connection...")
    else:
        print("Skipping database connection (no MONGODB_URL provided)")
    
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
    # Create OAuth2 scheme
    oauth2_scheme = OAuth2PasswordBearer(
        tokenUrl="/api/v1/auth/token",
        scheme_name="OAuth2PasswordBearer"
    )
    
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
    
    # Add OAuth2 security scheme to the app
    app.oauth2_scheme = oauth2_scheme
    
    # Include API routes
    app.include_router(api_router)
    
    # Root endpoint
    @app.get("/")
    async def root():
        return RedirectResponse(url="/docs")
    
    # Health check endpoint for Cloud Run
    @app.get("/health")
    async def health_check():
        return {"status": "healthy", "message": "Service is running"}
    
    return app


# Create the app instance
app = create_app()

# Uvicorn entrypoint
if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
