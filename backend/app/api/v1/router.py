"""
Main API Router - Aggregates all endpoint routers
"""
from fastapi import APIRouter
from app.api.v1.endpoints import (
    auth, 
    users, 
    health_profile, 
    chat, 
    emergency, 
    healthcare, 
    medicines, 
    medical_reports, 
    languages,
    metrics,
    debug
)

api_router = APIRouter()

# Include all endpoint routers with /v1 prefix
api_router.include_router(auth.router, prefix="/v1/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/v1/users", tags=["Users"])
api_router.include_router(health_profile.router, prefix="/v1/health-profile", tags=["Health Profile"])
api_router.include_router(chat.router, prefix="/v1/chat", tags=["Chat"])
api_router.include_router(emergency.router, prefix="/v1/emergency", tags=["Emergency"])
api_router.include_router(healthcare.router, prefix="/v1/healthcare", tags=["Healthcare Facilities"])
api_router.include_router(medicines.router, prefix="/v1/medicines", tags=["Medicines"])
api_router.include_router(medical_reports.router, prefix="/v1/medical-reports", tags=["Medical Reports"])
api_router.include_router(languages.router, prefix="/v1/languages", tags=["Languages"])
api_router.include_router(metrics.router, prefix="/v1/metrics", tags=["Metrics & Analytics"])
api_router.include_router(debug.router, prefix="/v1/debug", tags=["Debug & Troubleshooting"])
