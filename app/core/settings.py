import os
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Settings(BaseSettings):
    # API settings
    API_PREFIX: str = "/api"
    PROJECT_NAME: str = "Astro Ratan"
    
    # CORS settings
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",  # React frontend in development
        "http://localhost:8000",  # FastAPI docs
        "https://astroratan.com"  # Production domain
    ]
    
    # Supabase settings
    SUPABASE_URL: str = Field(default=os.getenv("SUPABASE_URL", ""))
    SUPABASE_KEY: str = Field(default=os.getenv("SUPABASE_KEY", ""))
    
    # OpenAI settings
    OPENAI_API_KEY: str = Field(default=os.getenv("OPENAI_API_KEY", ""))
    ASSISTANT_POOL_IDS: List[str] = Field(default=os.getenv("ASSISTANT_POOL_IDS", "").split(","))
    ASSISTANT_POOL_KEYS: List[str] = Field(default=os.getenv("ASSISTANT_POOL_KEYS", "").split(","))
    OPENAI_MODEL: str = Field(default=os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    
    # Astro Engine settings
    ASTRO_ENGINE_URL: str = Field(default=os.getenv("ASTRO_ENGINE_URL", "https://astro-engine-astro-engine-1052447119554.asia-south1.run.app"))
    ASTRO_ENGINE_API_KEY: str = Field(default=os.getenv("ASTRO_ENGINE_API_KEY", ""))
    
    # Logging settings
    LOG_LEVEL: str = Field(default=os.getenv("LOG_LEVEL", "INFO"))
    
    # Rate limiting
    RATE_LIMIT: int = Field(default=int(os.getenv("RATE_LIMIT", "60")))  # Requests per minute
    
    # Token optimization
    MAX_CHART_TOKENS: int = Field(default=int(os.getenv("MAX_CHART_TOKENS", "500")))
    
    # Redis cache settings
    REDIS_URL: str = Field(default=os.getenv("REDIS_URL", "redis://localhost:6379/0"))
    REDIS_TIMEOUT: int = Field(default=int(os.getenv("REDIS_TIMEOUT", "5")))  # Connection timeout in seconds
    
    # Cache TTL settings
    CACHE_TTL_NATAL: int = Field(default=int(os.getenv("CACHE_TTL_NATAL", "86400")))  # 24 hours
    CACHE_TTL_TRANSIT: int = Field(default=int(os.getenv("CACHE_TTL_TRANSIT", "3600")))  # 1 hour
    CACHE_TTL_STATIC_CHART: int = Field(default=int(os.getenv("CACHE_TTL_STATIC_CHART", "604800")))  # 7 days
    
    class Config:
        env_file = ".env"
        case_sensitive = True

# Create settings instance
settings = Settings()
