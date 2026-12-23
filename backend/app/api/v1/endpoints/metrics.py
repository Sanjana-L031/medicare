"""
Metrics API Endpoints
Provides system performance and accuracy metrics
"""
from fastapi import APIRouter, Depends, HTTPException, status
from app.core.dependencies import get_current_user
from app.services.metrics_service import metrics_service
from typing import Dict
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/", response_model=Dict)
async def get_all_metrics(current_user: dict = Depends(get_current_user)):
    """
    Get comprehensive system metrics
    
    Returns:
    - API performance metrics
    - OCR accuracy metrics
    - AI response metrics
    - Translation accuracy metrics
    - User activity metrics
    - System health status
    """
    try:
        metrics = await metrics_service.get_comprehensive_report()
        return metrics
    except Exception as e:
        logger.error(f"Error getting metrics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve metrics"
        )


@router.get("/accuracy", response_model=Dict)
async def get_accuracy_metrics(current_user: dict = Depends(get_current_user)):
    """
    Get overall system accuracy scores
    
    Returns:
    - Overall accuracy percentage
    - Component-wise accuracy (OCR, AI, Translation)
    - Confidence level
    """
    try:
        accuracy = metrics_service.calculate_overall_accuracy()
        return accuracy
    except Exception as e:
        logger.error(f"Error calculating accuracy: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to calculate accuracy"
        )


@router.get("/performance", response_model=Dict)
async def get_performance_metrics(current_user: dict = Depends(get_current_user)):
    """
    Get performance benchmarks
    
    Returns:
    - API response time vs target
    - AI response time vs target
    - OCR processing time vs target
    - Status (PASS/FAIL) for each metric
    """
    try:
        benchmarks = metrics_service.get_performance_benchmarks()
        return benchmarks
    except Exception as e:
        logger.error(f"Error getting performance metrics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve performance metrics"
        )


@router.get("/ocr", response_model=Dict)
async def get_ocr_metrics(current_user: dict = Depends(get_current_user)):
    """
    Get OCR-specific metrics
    
    Returns:
    - Total documents processed
    - Success rate
    - Average confidence score
    - Average processing time
    """
    try:
        ocr_metrics = metrics_service.get_ocr_metrics()
        return ocr_metrics
    except Exception as e:
        logger.error(f"Error getting OCR metrics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve OCR metrics"
        )


@router.get("/ai", response_model=Dict)
async def get_ai_metrics(current_user: dict = Depends(get_current_user)):
    """
    Get AI response metrics
    
    Returns:
    - Total AI requests
    - Success rate
    - Average response time
    - RAG usage rate
    - Languages used
    """
    try:
        ai_metrics = metrics_service.get_ai_metrics()
        return ai_metrics
    except Exception as e:
        logger.error(f"Error getting AI metrics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve AI metrics"
        )


@router.get("/translation", response_model=Dict)
async def get_translation_metrics(current_user: dict = Depends(get_current_user)):
    """
    Get translation accuracy metrics
    
    Returns:
    - Total translations
    - Success rate
    - Fallback rate
    - Average retries
    """
    try:
        trans_metrics = metrics_service.get_translation_metrics()
        return trans_metrics
    except Exception as e:
        logger.error(f"Error getting translation metrics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve translation metrics"
        )


@router.get("/health", response_model=Dict)
async def get_system_health(current_user: dict = Depends(get_current_user)):
    """
    Get system health status
    
    Returns:
    - Database health and response time
    - Ollama health and response time
    - Timestamp
    """
    try:
        health = await metrics_service.get_system_health()
        return health
    except Exception as e:
        logger.error(f"Error checking system health: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to check system health"
        )


@router.get("/activity", response_model=Dict)
async def get_user_activity(current_user: dict = Depends(get_current_user)):
    """
    Get user activity metrics
    
    Returns:
    - Count of each user action type
    - Reports uploaded
    - Medicines added
    - Chat messages
    - etc.
    """
    try:
        activity = metrics_service.get_user_activity_metrics()
        return activity
    except Exception as e:
        logger.error(f"Error getting activity metrics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve activity metrics"
        )
