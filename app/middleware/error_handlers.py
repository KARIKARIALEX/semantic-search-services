"""Global error handlers."""

from datetime import datetime
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class ErrorResponse(BaseModel):
    """Error response model."""
    error: str
    detail: str | None = None
    timestamp: str
    path: str | None = None


def setup_error_handlers(app: FastAPI):
    """Setup global error handlers."""
    
    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        """Handle HTTP exceptions."""
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(
                error=exc.detail,
                detail=str(exc.detail),
                timestamp=datetime.utcnow().isoformat(),
                path=str(request.url)
            ).dict()
        )
    
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        """Global exception handler."""
        return JSONResponse(
            status_code=500,
            content=ErrorResponse(
                error="Internal server error",
                detail=str(exc),
                timestamp=datetime.utcnow().isoformat(),
                path=str(request.url)
            ).dict()
        )
