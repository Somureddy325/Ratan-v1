import os
from dotenv import load_dotenv
from typing import List

# Load environment variables from .env file
load_dotenv()

# Load environment variables from .env file


class Settings:
    # API settings
    API_PREFIX: str = "/api"
    PROJECT_NAME: str = "Astro Ratan"
    
    # CORS settings - allow localhost and production domain
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",  # React frontend in development
        "http://localhost:8000",  # FastAPI docs
        "https://astroratan.com"  # Production domain
    ]
    
    # Database settings - Environment variables only (no fallbacks for security)
    DB_NAME: str = os.getenv("DB_NAME", "postgres")  # Safe default
    DB_USER: str = os.getenv("DB_USER")  # Required - no fallback
    DB_PASSWORD: str = os.getenv("DB_PASSWORD")  # Required - no fallback  
    DB_HOST: str = os.getenv("DB_HOST")  # Required - no fallback
    DB_PORT: int = int(os.getenv("DB_PORT", "5432"))  # Safe default
    
    # For backward compatibility
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_KEY: str = os.getenv("SUPABASE_KEY", "")
    
    # OpenAI settings
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_ASSISTANT_ID: str = os.getenv("OPENAI_ASSISTANT_ID", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4-mini")
    
    # Astro Engine settings
    ASTRO_ENGINE_URL: str = os.getenv("ASTRO_ENGINE_URL","https://astro-engine-astro-engine-1052447119554.asia-south1.run.app")
    ASTRO_ENGINE_API_KEY: str = os.getenv("ASTRO_ENGINE_API_KEY", "")
    
    # Logging settings
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    # Rate limiting
    RATE_LIMIT: int = int(os.getenv("RATE_LIMIT", "60"))  # Requests per minute
    
    # Token optimization
    MAX_CHART_TOKENS: int = int(os.getenv("MAX_CHART_TOKENS", "500"))
    
    # OTPless settings
    CLIENT_ID_OTP: str = os.getenv("CLIENT_ID_OTP", "")
    CLIENT_SECRET_OTP: str = os.getenv("CLIENT_SECRET_OTP", "")
    APP_ID_OTP: str = os.getenv("APP_ID_OTP", "")
    
    # JWT Authentication settings (Phase 1: Authentication Integration)
    JWT_SECRET: str = os.getenv("JWT_SECRET")  # Required - no fallback for security
    JWT_ALGORITHM: str = "HS256"  # Industry standard algorithm
    JWT_EXPIRATION_HOURS: int = int(os.getenv("JWT_EXPIRATION_HOURS", "24"))  # Safe default: 24 hours
    JWT_ISSUER: str = os.getenv("JWT_ISSUER", "astro-ratan-v02")  # Token issuer identification
    
    # WebSocket Authentication settings (Phase 1: Feature flags for safe rollout)
    WEBSOCKET_AUTH_ENABLED: bool = os.getenv("WEBSOCKET_AUTH_ENABLED", "false").lower() == "true"  # Default: disabled for safe rollout
    WEBSOCKET_JWT_REQUIRED: bool = os.getenv("WEBSOCKET_JWT_REQUIRED", "false").lower() == "true"  # Default: optional for graceful fallback
    WEBSOCKET_AUTH_ROLLOUT_PERCENTAGE: int = int(os.getenv("WEBSOCKET_AUTH_ROLLOUT_PERCENTAGE", "0"))  # Default: 0% rollout
    
    # WebSocket Input Validation settings (RISK-003 Mitigation)
    ENABLE_INPUT_VALIDATION: bool = os.getenv("ENABLE_INPUT_VALIDATION", "true").lower() == "true"  # Default: enabled for security
    MAX_MESSAGE_LENGTH: int = int(os.getenv("MAX_MESSAGE_LENGTH", "2000"))  # Default: 2000 chars (DoS protection)
    VALIDATION_DEBUG_MODE: bool = os.getenv("VALIDATION_DEBUG_MODE", "false").lower() == "true"  # Default: disabled
    
    # Legacy WebSocket settings (deprecated in Phase 2)
    REQUIRE_WS_AUTH: bool = os.getenv("REQUIRE_WS_AUTH", "false").lower() == "true"  # Backward compatibility
    WS_AUTH_GRACE_PERIOD_SECONDS: int = int(os.getenv("WS_AUTH_GRACE_PERIOD_SECONDS", "30"))  # Grace period for auth failures
    
    # Redis Cache Settings
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    REDIS_PASSWORD: str = os.getenv("REDIS_PASSWORD", "")
    
    # Cache TTLs in seconds
    CACHE_TTL_NATAL: int = int(os.getenv("CACHE_TTL_NATAL", "86400"))  # 24 hours
    CACHE_TTL_TRANSIT: int = int(os.getenv("CACHE_TTL_TRANSIT", "3600"))  # 1 hour
    CACHE_TTL_STATIC_CHART: int = int(os.getenv("CACHE_TTL_STATIC_CHART", "604800"))  # 7 days
    CACHE_ENABLED: bool = os.getenv("CACHE_ENABLED", "true").lower() == "true"
    
    # Redis connection pool settings
    REDIS_MAX_CONNECTIONS: int = int(os.getenv("REDIS_MAX_CONNECTIONS", "20"))
    REDIS_TIMEOUT: int = int(os.getenv("REDIS_TIMEOUT", "5"))  # seconds
    
    # Phase 3: Redis Connection Management Settings (ENABLED FOR PRODUCTION SCALING)
    USE_REDIS_CONNECTIONS: bool = os.getenv("USE_REDIS_CONNECTIONS", "true").lower() == "true"  # Default: ENABLED for horizontal scaling
    REDIS_CONNECTION_POOL_SIZE: int = int(os.getenv("REDIS_CONNECTION_POOL_SIZE", "50"))  # Increased pool size for high concurrency
    REDIS_SOCKET_KEEPALIVE: bool = os.getenv("REDIS_SOCKET_KEEPALIVE", "true").lower() == "true"  # Keep connections alive
    REDIS_HEALTH_CHECK_INTERVAL: int = int(os.getenv("REDIS_HEALTH_CHECK_INTERVAL", "30"))  # Health check interval in seconds
    
    # WebSocket Redis Configuration (OPTIMIZED FOR HIGH SCALE)
    WS_CONNECTION_TTL: int = int(os.getenv("WS_CONNECTION_TTL", "3600"))  # 1 hour TTL for connection state (increased from 30 min)
    WS_MAX_CONNECTIONS_PER_USER: int = int(os.getenv("WS_MAX_CONNECTIONS_PER_USER", "5"))  # Max connections per user (increased from 3)
    WS_REDIS_KEY_PREFIX: str = os.getenv("WS_REDIS_KEY_PREFIX", "ws_connections")  # Redis key prefix for WebSocket state
    
    # WebSocket Connection Management Settings
    WS_CONNECTION_TTL: int = int(os.getenv("WS_CONNECTION_TTL", "1800"))  # 30 minutes TTL for connections
    WS_MAX_CONNECTIONS_PER_USER: int = int(os.getenv("WS_MAX_CONNECTIONS_PER_USER", "3"))  # Max connections per user
    WS_CONNECTION_CLEANUP_INTERVAL: int = int(os.getenv("WS_CONNECTION_CLEANUP_INTERVAL", "300"))  # 5 minutes cleanup interval
    WS_REDIS_KEY_PREFIX: str = os.getenv("WS_REDIS_KEY_PREFIX", "ws_connections")  # Redis key prefix for connections


# Create settings instance
settings = Settings()

# For backward compatibility, also export individual settings
API_PREFIX = settings.API_PREFIX
PROJECT_NAME = settings.PROJECT_NAME
CORS_ORIGINS = settings.CORS_ORIGINS
SUPABASE_URL = settings.SUPABASE_URL
SUPABASE_KEY = settings.SUPABASE_KEY
OPENAI_API_KEY = settings.OPENAI_API_KEY
OPENAI_ASSISTANT_ID = settings.OPENAI_ASSISTANT_ID
OPENAI_MODEL = settings.OPENAI_MODEL
ASTRO_ENGINE_URL = settings.ASTRO_ENGINE_URL
ASTRO_ENGINE_API_KEY = settings.ASTRO_ENGINE_API_KEY
LOG_LEVEL = settings.LOG_LEVEL
RATE_LIMIT = settings.RATE_LIMIT
MAX_CHART_TOKENS = settings.MAX_CHART_TOKENS