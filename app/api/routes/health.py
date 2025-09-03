"""
Health check endpoints for monitoring service status
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any
import asyncio
import redis
import asyncpg
from datetime import datetime

from app.core.config import settings
from app.services.websocket.connection_manager import get_connection_manager

router = APIRouter()

@router.get("/health")
async def health_check() -> Dict[str, Any]:
    """
    Comprehensive health check endpoint
    
    Returns:
        Dict containing service health status
    """
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0",  # Update this with your app version
        "services": {}
    }
    
    # Check database connectivity
    try:
        # Build database URL from settings
        if all([settings.DB_USER, settings.DB_PASSWORD, settings.DB_HOST, settings.DB_NAME]):
            db_url = f"postgresql://{settings.DB_USER}:{settings.DB_PASSWORD}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
            conn = await asyncpg.connect(db_url)
            await conn.execute("SELECT 1")
            await conn.close()
            health_status["services"]["database"] = {
                "status": "healthy",
                "details": "PostgreSQL connection successful"
            }
        else:
            health_status["services"]["database"] = {
                "status": "not_configured",
                "details": "Database credentials not configured"
            }
    except Exception as e:
        health_status["services"]["database"] = {
            "status": "unhealthy",
            "details": f"Database connection failed: {str(e)}"
        }
        health_status["status"] = "degraded"
    
    # Check Redis connectivity
    try:
        if hasattr(settings, 'REDIS_URL') and settings.REDIS_URL:
            redis_client = redis.Redis.from_url(settings.REDIS_URL)
            redis_client.ping()
            health_status["services"]["redis"] = {
                "status": "healthy",
                "details": "Redis connection successful"
            }
        else:
            health_status["services"]["redis"] = {
                "status": "disabled",
                "details": "Redis not configured"
            }
    except Exception as e:
        health_status["services"]["redis"] = {
            "status": "unhealthy",
            "details": f"Redis connection failed: {str(e)}"
        }
        if health_status["status"] == "healthy":
            health_status["status"] = "degraded"
    
    # Check WebSocket connection manager
    try:
        cm = get_connection_manager()
        stats = cm.get_connection_stats()
        health_status["services"]["websocket"] = {
            "status": "healthy",
            "details": "Connection manager operational",
            "stats": stats
        }
    except Exception as e:
        health_status["services"]["websocket"] = {
            "status": "unhealthy",
            "details": f"Connection manager failed: {str(e)}"
        }
        health_status["status"] = "degraded"
    
    # Return appropriate HTTP status
    if health_status["status"] == "unhealthy":
        raise HTTPException(status_code=503, detail=health_status)
    
    return health_status

@router.get("/health/liveness")
async def liveness_check() -> Dict[str, str]:
    """
    Kubernetes liveness probe endpoint
    
    Returns:
        Simple status for liveness checking
    """
    return {
        "status": "alive",
        "timestamp": datetime.utcnow().isoformat()
    }

@router.get("/health/readiness")
async def readiness_check() -> Dict[str, Any]:
    """
    Kubernetes readiness probe endpoint
    
    Returns:
        Status indicating if the service is ready to accept traffic
    """
    try:
        # Quick database check
        if all([settings.DB_USER, settings.DB_PASSWORD, settings.DB_HOST, settings.DB_NAME]):
            db_url = f"postgresql://{settings.DB_USER}:{settings.DB_PASSWORD}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
            conn = await asyncpg.connect(db_url)
            await conn.execute("SELECT 1")
            await conn.close()
        
        # Quick Redis check (if enabled)
        if hasattr(settings, 'REDIS_URL') and settings.REDIS_URL:
            redis_client = redis.Redis.from_url(settings.REDIS_URL)
            redis_client.ping()
        
        return {
            "status": "ready",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        raise HTTPException(
            status_code=503, 
            detail={
                "status": "not_ready",
                "reason": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
        )
