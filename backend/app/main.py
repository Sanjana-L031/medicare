"""
FastAPI Application Factory
Includes security headers, CORS, middleware configuration, and metrics tracking
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from starlette.middleware.base import BaseHTTPMiddleware
import time
import logging

from app.core.config import settings
from app.core.database import connect_to_mongo, close_mongo_connection
from app.api.v1.router import api_router
from app.services.metrics_service import metrics_service

logger = logging.getLogger(__name__)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Add security headers to all responses
    """
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        
        # Security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        # Remove server header for security (if exists)
        if "server" in response.headers:
            del response.headers["server"]
        
        return response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Log requests (without sensitive data)
    """
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        # Log request (without auth headers or body)
        logger.info(f"Request: {request.method} {request.url.path}")
        
        response = await call_next(request)
        
        # Log response time
        process_time = time.time() - start_time
        response.headers["X-Process-Time"] = str(process_time)
        
        logger.info(f"Response: {response.status_code} ({process_time:.3f}s)")
        
        return response


class MetricsMiddleware(BaseHTTPMiddleware):
    """
    Track API call metrics automatically
    """
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        # Execute request
        response = await call_next(request)
        
        # Calculate response time
        response_time = time.time() - start_time
        
        # Track metrics (exclude health check and metrics endpoints to avoid inflation)
        if not request.url.path.startswith('/health') and not request.url.path.startswith('/api/v1/metrics'):
            metrics_service.track_api_call(
                endpoint=request.url.path,
                method=request.method,
                status_code=response.status_code,
                response_time=response_time
            )
        
        return response


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler
    """
    # Startup
    await connect_to_mongo()
    print("✅ Connected to MongoDB")
    print(f"🚀 Server running on http://{settings.BACKEND_HOST}:{settings.BACKEND_PORT}")
    print(f"📚 API Documentation: http://{settings.BACKEND_HOST}:{settings.BACKEND_PORT}/docs")
    print(f"📊 Metrics Dashboard: http://{settings.BACKEND_HOST}:{settings.BACKEND_PORT}/api/v1/metrics")
    
    yield
    
    # Shutdown
    await close_mongo_connection()
    print("❌ Closed MongoDB connection")


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-Powered Healthcare Assistant API for Indian Users",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],  # Explicit methods
    allow_headers=["Authorization", "Content-Type"],  # Explicit headers
    max_age=3600,  # Cache preflight requests for 1 hour
)

# Add metrics tracking middleware (first, so it tracks everything)
app.add_middleware(MetricsMiddleware)

# Add security headers middleware
app.add_middleware(SecurityHeadersMiddleware)

# Add request logging middleware (in development/debug mode)
if settings.DEBUG:
    app.add_middleware(RequestLoggingMiddleware)


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """
    Root endpoint - Health check
    """
    return JSONResponse(
        content={
            "message": "Welcome to AI Healthcare Assistant API",
            "version": settings.APP_VERSION,
            "status": "healthy",
            "docs": "/docs",
            "metrics": "/api/v1/metrics"
        }
    )


@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint
    """
    return JSONResponse(
        content={
            "status": "healthy",
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION
        }
    )


# Include API router
app.include_router(api_router, prefix="/api")

