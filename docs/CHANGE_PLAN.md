# Change Plan - Astro Ratan Week 1 Implementation

## 1. Implementation Sequence (Prioritized by Risk)

### Phase 1: Authentication Integration (Days 1-2)
**Priority**: 🔴 **CRITICAL** - Security vulnerability fix
**Risk Level**: HIGH (Breaking change for all WebSocket clients)

#### Step 1.1: JWT Secret and Configuration
```python
# app/core/config.py - Add JWT configuration
class Settings:
    # ... existing config ...
    
    # JWT Authentication
    JWT_SECRET: str = os.getenv("JWT_SECRET", "fallback-secret-for-dev")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = int(os.getenv("JWT_EXPIRATION_HOURS", "24"))
    
    # Feature flags for gradual rollout
    REQUIRE_WS_AUTH: bool = os.getenv("REQUIRE_WS_AUTH", "false").lower() == "true"
```

#### Step 1.2: JWT Utilities
```python
# app/utils/jwt_handler.py - NEW FILE
import jwt
from datetime import datetime, timedelta
from typing import Optional
from app.core.config import settings

def create_jwt_token(user_id: str) -> str:
    """Create JWT token for user"""
    payload = {
        "user_id": user_id,
        "exp": datetime.utcnow() + timedelta(hours=settings.JWT_EXPIRATION_HOURS),
        "iat": datetime.utcnow(),
        "type": "websocket_access"
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

def verify_jwt_token(token: str) -> Optional[str]:
    """Verify JWT token and return user_id if valid"""
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        return payload.get("user_id")
    except jwt.ExpiredSignatureError:
        raise ValueError("Token has expired")
    except jwt.InvalidTokenError:
        raise ValueError("Invalid token")
```

#### Step 1.3: OTPLess JWT Extension
```python
# app/api/routes/auth.py - MODIFY existing verify_otp function
# Add JWT issuance after successful OTP verification (around line 150)

@router.post("/verify-otp", response_model=VerifyOtpResponse)
async def verify_otp(request: VerifyOtpRequest):
    # ... existing OTPLess verification logic ...
    
    if response.status_code == 200:
        # ... existing success logic ...
        
        # NEW: Issue JWT token after successful verification
        from app.utils.jwt_handler import create_jwt_token
        jwt_token = create_jwt_token(request.phone_number)  # Use phone as user_id for now
        
        return VerifyOtpResponse(
            success=True,
            message="OTP verified successfully",
            jwt_token=jwt_token,  # NEW field
            user_data={"phone_number": request.phone_number}
        )
```

#### Step 1.4: WebSocket Authentication Dependency
```python
# app/api/dependencies.py - ADD new auth dependency
from fastapi import HTTPException, Query
from app.utils.jwt_handler import verify_jwt_token

async def validate_websocket_auth(token: str = Query(...), user_id: str = str) -> str:
    """Validate JWT token for WebSocket connection"""
    if not settings.REQUIRE_WS_AUTH:
        return user_id  # Bypass auth if feature flag disabled
    
    try:
        token_user_id = verify_jwt_token(token)
        if token_user_id != user_id:
            raise HTTPException(status_code=401, detail="Token user_id mismatch")
        return user_id
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))
```

#### Step 1.5: WebSocket Route Modification
```python
# app/api/routes/websockets.py - MODIFY existing endpoint
from app.api.dependencies import validate_websocket_auth
from fastapi import Depends, Query
from typing import Optional

@router.websocket("/ws/assistant/{user_id}")
async def assistant_websocket(
    websocket: WebSocket, 
    user_id: str,
    token: Optional[str] = Query(None),  # Optional for backward compatibility
    validated_user: str = Depends(validate_websocket_auth)  # NEW
):
    connection_manager = get_connection_manager()
    await connection_manager.connect(websocket, user_id)
    handler = message_handler.get_message_handler()
    try:
        while True:
            data = await websocket.receive_json()
            await handler.handle_message(user_id, data)
    except WebSocketDisconnect:
        connection_manager.disconnect(user_id)
        print(f"Client disconnected: {user_id}")
    except Exception as e:
        await websocket.send_json({"error": str(e)})
```

**Testing Requirements for Phase 1**:
- [ ] OTPLess verify → JWT issuance → WebSocket connection flow
- [ ] Invalid JWT token → connection rejected with 401
- [ ] Feature flag REQUIRE_WS_AUTH=false → backward compatibility
- [ ] Load test with JWT tokens (10-50 concurrent connections)

### Phase 2: Input Validation (Days 3-4)
**Priority**: 🟡 **HIGH** - Prevent malformed data processing
**Risk Level**: MEDIUM (Potential message rejection)

#### Step 2.1: WebSocket Message Model
```python
# app/api/models/websocket.py - NEW FILE
from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any

class WebSocketInputMessage(BaseModel):
    """Input validation for WebSocket messages"""
    question: Optional[str] = Field(None, min_length=1, max_length=2000)
    message: Optional[str] = Field(None, min_length=1, max_length=2000)  # Fallback field
    thread_id: Optional[str] = Field(None, max_length=100)
    conversation_id: Optional[str] = Field(None, max_length=100)
    
    @validator('question', 'message', pre=True)
    def strip_whitespace(cls, v):
        return v.strip() if isinstance(v, str) else v
    
    @validator('question')
    def validate_question_or_message(cls, v, values):
        # Preserve message_handler.py:31-34 fallback logic
        if not v and not values.get('message'):
            raise ValueError('Either question or message field is required')
        return v
    
    class Config:
        str_strip_whitespace = True
        
class WebSocketOutputMessage(BaseModel):
    """Output format for WebSocket responses"""
    type: str = Field(..., description="Message type: assistant_response, error, status")
    data: Dict[str, Any] = Field(..., description="Response payload")
```

#### Step 2.2: WebSocket Route Input Validation
```python
# app/api/routes/websockets.py - MODIFY message receiving logic
from app.api.models.websocket import WebSocketInputMessage, WebSocketOutputMessage
from pydantic import ValidationError

@router.websocket("/ws/assistant/{user_id}")
async def assistant_websocket(
    websocket: WebSocket, 
    user_id: str,
    token: Optional[str] = Query(None),
    validated_user: str = Depends(validate_websocket_auth)
):
    connection_manager = get_connection_manager()
    await connection_manager.connect(websocket, user_id)
    handler = message_handler.get_message_handler()
    
    try:
        while True:
            raw_data = await websocket.receive_json()
            
            # NEW: Input validation
            try:
                validated_message = WebSocketInputMessage(**raw_data)
                
                # Preserve fallback logic from message_handler.py:31-34
                processed_data = validated_message.dict()
                if not processed_data['question'] and processed_data['message']:
                    processed_data['question'] = processed_data['message']
                
                await handler.handle_message(user_id, processed_data)
                
            except ValidationError as e:
                error_response = WebSocketOutputMessage(
                    type="error",
                    data={
                        "message": "Invalid message format",
                        "details": str(e),
                        "example": {
                            "question": "What is my career outlook?",
                            "thread_id": "optional",
                            "conversation_id": "optional"
                        }
                    }
                )
                await websocket.send_json(error_response.dict())
                continue  # Don't break connection, wait for valid message
                
    except WebSocketDisconnect:
        connection_manager.disconnect(user_id)
        print(f"Client disconnected: {user_id}")
    except Exception as e:
        await websocket.send_json({"error": str(e)})
```

**Testing Requirements for Phase 2**:
- [ ] Valid message formats: `{"question": "..."}` and `{"message": "..."}`
- [ ] Message length validation (1-2000 characters)
- [ ] Empty/missing field validation with graceful error responses
- [ ] Backward compatibility with existing message formats
- [ ] Fallback logic preservation (question → message)

### Phase 3: Redis Connection Management (Days 5-6)
**Priority**: 🟡 **HIGH** - Singleton pattern elimination for scalability
**Risk Level**: HIGH (Data migration, connection loss during deployment)

#### Step 3.1: Redis Connection Schema Design
```python
# app/services/redis/connection_store.py - NEW FILE
import redis
import json
import time
import os
from typing import Dict, Optional, Set
from app.core.config import settings

class RedisConnectionStore:
    """Redis-backed WebSocket connection storage"""
    
    def __init__(self):
        self.redis_client = redis.Redis.from_url(
            settings.REDIS_URL, 
            decode_responses=True,
            max_connections=settings.REDIS_MAX_CONNECTIONS
        )
        self.local_connections: Dict[str, Any] = {}  # FastAPI WebSocket objects (not serializable)
    
    async def store_connection(self, user_id: str, websocket_id: str, metadata: Dict):
        """Store connection metadata in Redis"""
        connection_data = {
            "websocket_id": websocket_id,
            "connected_at": time.time(),
            "process_id": os.getpid(),
            "metadata": metadata
        }
        
        # HSET pattern as specified in requirements
        await self.redis_client.hset(
            "ws_connections", 
            user_id, 
            json.dumps(connection_data)
        )
        
        # Set TTL for cleanup (30 minutes as specified)
        await self.redis_client.expire("ws_connections", 1800)
    
    async def get_connection_info(self, user_id: str) -> Optional[Dict]:
        """Retrieve connection metadata from Redis"""
        data = await self.redis_client.hget("ws_connections", user_id)
        return json.loads(data) if data else None
    
    async def remove_connection(self, user_id: str):
        """Remove connection from Redis"""
        await self.redis_client.hdel("ws_connections", user_id)
    
    async def get_all_connections(self) -> Dict[str, Dict]:
        """Get all active connections from Redis"""
        all_data = await self.redis_client.hgetall("ws_connections")
        return {k: json.loads(v) for k, v in all_data.items()}
```

#### Step 3.2: Modified Connection Manager
```python
# app/services/websocket/connection_manager.py - MAJOR REFACTOR
from app.services.redis.connection_store import RedisConnectionStore
import uuid

class ConnectionManager:
    """WebSocket connection manager with Redis backing"""
    
    def __init__(self):
        self.redis_store = RedisConnectionStore()
        self.active_connections: Dict[str, WebSocket] = {}  # Local process only
        self.user_conversations: Dict[str, str] = {}  # Keep for backward compatibility
    
    async def connect(self, websocket: WebSocket, user_id: str) -> None:
        try:
            await websocket.accept()
            
            # Store locally (for this process)
            self.active_connections[user_id] = websocket
            
            # Store in Redis (for cross-process visibility)
            websocket_id = f"{user_id}_{uuid.uuid4()}"
            await self.redis_store.store_connection(
                user_id, 
                websocket_id, 
                {"connection_type": "assistant"}
            )
            
            logger.info(f"WebSocket client connected: {user_id} (stored in Redis)")
            
        except Exception as e:
            logger.error(f"Error connecting WebSocket client: {str(e)}")
            raise

    def disconnect(self, user_id: str) -> None:
        try:
            # Remove from local storage
            if user_id in self.active_connections:
                del self.active_connections[user_id]
            
            # Remove from Redis (async operation, fire-and-forget)
            import asyncio
            asyncio.create_task(self.redis_store.remove_connection(user_id))
            
            logger.info(f"WebSocket client disconnected: {user_id} (removed from Redis)")
            
        except Exception as e:
            logger.error(f"Error disconnecting WebSocket client: {str(e)}")

    async def send_message(self, user_id: str, message_type: str, data: Dict[str, Any]) -> None:
        # Check local connections first (same process)
        if user_id in self.active_connections:
            websocket = self.active_connections[user_id]
            try:
                message = {
                    "type": message_type,
                    "data": data,
                    "timestamp": time.time()
                }
                await websocket.send_json(message)
                logger.debug(f"Message sent to {user_id}: {message_type}")
                return
            except Exception as e:
                logger.warning(f"Failed to send to local connection {user_id}: {e}")
                # Connection broken, clean up
                self.disconnect(user_id)
        
        # If not found locally, log for debugging (cross-process messaging not implemented yet)
        logger.warning(f"User {user_id} not connected to this process for message: {message_type}")

# Singleton replacement - dependency injection ready
_connection_manager = None

def get_connection_manager() -> ConnectionManager:
    global _connection_manager
    if _connection_manager is None:
        _connection_manager = ConnectionManager()
    return _connection_manager
```

#### Step 3.3: Migration Testing Script
```python
# scripts/test_redis_migration.py - NEW FILE
import asyncio
import json
from app.services.redis.connection_store import RedisConnectionStore

async def test_redis_migration():
    """Test Redis connection storage before deploying"""
    
    store = RedisConnectionStore()
    
    # Test 1: Store and retrieve connection
    test_user = "migration_test_user"
    test_data = {
        "websocket_id": f"{test_user}_12345",
        "connected_at": time.time(),
        "process_id": 12345
    }
    
    await store.store_connection(test_user, test_data["websocket_id"], {"test": True})
    retrieved = await store.get_connection_info(test_user)
    
    assert retrieved["websocket_id"] == test_data["websocket_id"]
    print("✅ Redis storage/retrieval test passed")
    
    # Test 2: Multiple connections
    for i in range(10):
        user_id = f"test_user_{i}"
        await store.store_connection(user_id, f"ws_{i}", {"batch": True})
    
    all_connections = await store.get_all_connections()
    assert len(all_connections) >= 10
    print("✅ Multiple connection storage test passed")
    
    # Test 3: TTL validation
    import redis
    redis_client = redis.Redis.from_url("redis://localhost:6379/0")
    ttl = redis_client.ttl("ws_connections")
    assert 1700 < ttl <= 1800  # 30 minute TTL
    print("✅ TTL validation test passed")
    
    # Cleanup
    redis_client.delete("ws_connections")
    print("✅ Redis migration tests completed successfully")

if __name__ == "__main__":
    asyncio.run(test_redis_migration())
```

**Testing Requirements for Phase 3**:
- [ ] Redis connection metadata storage and retrieval
- [ ] Connection cleanup on disconnect (local + Redis)
- [ ] TTL validation (30 minutes as specified)
- [ ] Migration from singleton without connection loss (backup/restore process)
- [ ] 50+ concurrent connections using Redis backing

### Phase 4: Docker Infrastructure (Day 7)
**Priority**: 🟢 **MEDIUM** - Infrastructure standardization
**Risk Level**: MEDIUM (Environment variable alignment)

#### Step 4.1: Production Dockerfile
```dockerfile
# Dockerfile - Replace empty file
FROM python:3.12-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    POETRY_NO_INTERACTION=1 \
    POETRY_VENV_IN_PROJECT=1 \
    POETRY_CACHE_DIR=/tmp/poetry_cache

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create app user
RUN useradd --create-home --shell /bin/bash app

# Set work directory
WORKDIR /app

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Change ownership to app user
RUN chown -R app:app /app
USER app

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Run application
CMD ["gunicorn", "main:app", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8000", "--access-logfile", "-", "--error-logfile", "-"]
```

#### Step 4.2: Development Docker Compose
```yaml
# docker-compose.yml - Replace empty file
version: '3.8'

services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      # Database
      - DB_HOST=postgres
      - DB_PORT=5432
      - DB_NAME=astro_ratan
      - DB_USER=postgres
      - DB_PASSWORD=development_password
      
      # Redis
      - REDIS_URL=redis://redis:6379/0
      - CACHE_TTL_TRANSIT=3600
      
      # Authentication
      - JWT_SECRET=development-jwt-secret-change-in-production
      - REQUIRE_WS_AUTH=true
      
      # OTPLess (use env file for secrets)
      - CLIENT_ID_OTP=${CLIENT_ID_OTP}
      - CLIENT_SECRET_OTP=${CLIENT_SECRET_OTP}
      - APP_ID_OTP=${APP_ID_OTP}
      
      # OpenAI
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - OPENAI_MODEL=gpt-4o-mini
      - MAX_CHART_TOKENS=500
      
      # Astro Engine
      - ASTRO_ENGINE_URL=${ASTRO_ENGINE_URL}
      - ASTRO_ENGINE_API_KEY=${ASTRO_ENGINE_API_KEY}
      
      # Logging
      - LOG_LEVEL=DEBUG
      - DEBUG=true
      
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_started
    volumes:
      - ./.env:/app/.env:ro
    restart: unless-stopped

  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: astro_ratan
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: development_password
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./sql/:/docker-entrypoint-initdb.d/
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 10s
      timeout: 5s
      retries: 5
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5
    restart: unless-stopped

volumes:
  postgres_data:
  redis_data:

networks:
  default:
    name: astro_ratan_network
```

#### Step 4.3: Environment Configuration Cleanup
```python
# app/core/config.py - Remove hardcoded database values from client.py:29-32
class Settings:
    # Database - remove hardcoded values, use env vars only
    DB_HOST: str = os.getenv("DB_HOST", "localhost")
    DB_PORT: int = int(os.getenv("DB_PORT", "5432"))
    DB_NAME: str = os.getenv("DB_NAME", "astro_ratan")
    DB_USER: str = os.getenv("DB_USER", "postgres")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "")
    
    # Validation for required settings
    def __post_init__(self):
        if not self.DB_PASSWORD:
            raise ValueError("DB_PASSWORD environment variable is required")
        if not self.CLIENT_ID_OTP:
            raise ValueError("CLIENT_ID_OTP environment variable is required")
```

```python
# app/services/supabase/client.py - REMOVE hardcoded credentials (lines 29-32)
async def initialize(self):
    """Initialize the PostgreSQL connection pool"""
    if self._initialized:
        return
        
    try:
        # Use environment variables instead of hardcoded values
        self._pool = await asyncpg.create_pool(
            host=settings.DB_HOST,
            port=settings.DB_PORT,
            database=settings.DB_NAME,
            user=settings.DB_USER,
            password=settings.DB_PASSWORD,
            min_size=1,
            max_size=4,  # Keep existing pool size
            command_timeout=60,
            timeout=10.0
        )
        
        logger.info(f"Connected to database: {settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}")
        self._initialized = True
        
    except Exception as e:
        logger.error(f"Failed to create PostgreSQL connection pool: {str(e)}")
        raise DatabaseError(f"Database connection failed: {str(e)}")
```

**Testing Requirements for Phase 4**:
- [ ] Docker build succeeds without errors
- [ ] docker-compose up starts all services (app, postgres, redis)
- [ ] Environment variable injection working correctly
- [ ] Health checks passing for all services
- [ ] WebSocket connections working through Docker
- [ ] Database connection using env vars (not hardcoded)

## 2. Risk Mitigation Strategies

### Pre-Implementation Backup
```bash
# Create backup branch before changes
git checkout -b backup-before-week1-changes
git push origin backup-before-week1-changes

# Tag current state
git tag -a v0.1.0-pre-week1 -m "Backup before Week 1 changes"
git push origin v0.1.0-pre-week1
```

### Feature Flag Configuration
```python
# app/core/config.py - Feature flags for gradual rollout
class Settings:
    # ... existing config ...
    
    # Feature flags for safe deployment
    REQUIRE_WS_AUTH: bool = os.getenv("REQUIRE_WS_AUTH", "false").lower() == "true"
    ENABLE_INPUT_VALIDATION: bool = os.getenv("ENABLE_INPUT_VALIDATION", "true").lower() == "true"
    USE_REDIS_CONNECTIONS: bool = os.getenv("USE_REDIS_CONNECTIONS", "false").lower() == "true"
    
    # Rollback capabilities
    FALLBACK_TO_SINGLETON: bool = os.getenv("FALLBACK_TO_SINGLETON", "true").lower() == "true"
```

### Circuit Breaker Implementation
```python
# app/utils/circuit_breaker.py - NEW FILE
import asyncio
import time
from typing import Callable, Any
from enum import Enum

class CircuitState(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"

class CircuitBreaker:
    """Circuit breaker for external service calls"""
    
    def __init__(self, failure_threshold: int = 5, timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = CircuitState.CLOSED
    
    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with circuit breaker protection"""
        
        if self.state == CircuitState.OPEN:
            if time.time() - self.last_failure_time > self.timeout:
                self.state = CircuitState.HALF_OPEN
            else:
                raise Exception("Circuit breaker is OPEN")
        
        try:
            result = await func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise
    
    def _on_success(self):
        self.failure_count = 0
        self.state = CircuitState.CLOSED
    
    def _on_failure(self):
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN

# Usage in Redis operations
redis_circuit_breaker = CircuitBreaker(failure_threshold=3, timeout=30)

async def safe_redis_operation(operation: Callable):
    """Execute Redis operation with circuit breaker"""
    try:
        return await redis_circuit_breaker.call(operation)
    except Exception:
        # Fallback to in-memory storage
        logger.warning("Redis circuit breaker activated, falling back to in-memory storage")
        return None
```

### Rollback Procedures
```python
# scripts/rollback_procedures.py - NEW FILE
import os
import subprocess

def rollback_to_singleton():
    """Rollback connection manager to singleton pattern"""
    print("🔄 Initiating rollback to singleton pattern...")
    
    # Set environment variables to disable new features
    os.environ["USE_REDIS_CONNECTIONS"] = "false"
    os.environ["FALLBACK_TO_SINGLETON"] = "true"
    
    # Restart application (deployment-specific)
    print("✅ Rollback completed - using singleton connection manager")

def disable_authentication():
    """Disable WebSocket authentication requirement"""
    print("🔄 Disabling WebSocket authentication...")
    
    os.environ["REQUIRE_WS_AUTH"] = "false"
    
    print("✅ Authentication disabled - WebSocket connections open")

def rollback_input_validation():
    """Disable input validation for emergency rollback"""
    print("🔄 Disabling input validation...")
    
    os.environ["ENABLE_INPUT_VALIDATION"] = "false"
    
    print("✅ Input validation disabled - accepting all message formats")
```

## 3. Monitoring and Logging Enhancements

### Structured Logging for Changes
```python
# app/utils/change_logging.py - NEW FILE
import logging
import json
from datetime import datetime
from typing import Dict, Any

class ChangeLogger:
    """Structured logging for Week 1 changes"""
    
    def __init__(self, component: str):
        self.component = component
        self.logger = logging.getLogger(f"week1_changes.{component}")
    
    def log_change_event(self, event_type: str, details: Dict[str, Any]):
        """Log change-related events with structured data"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "component": self.component,
            "event_type": event_type,
            "details": details,
            "week1_change": True
        }
        
        self.logger.info(json.dumps(log_entry))
    
    def log_auth_event(self, user_id: str, event: str, success: bool, details: str = ""):
        """Log authentication events"""
        self.log_change_event("auth", {
            "user_id": user_id,
            "event": event,
            "success": success,
            "details": details
        })
    
    def log_validation_event(self, message_type: str, valid: bool, error: str = ""):
        """Log input validation events"""
        self.log_change_event("validation", {
            "message_type": message_type,
            "valid": valid,
            "error": error
        })
    
    def log_redis_event(self, operation: str, success: bool, user_id: str = "", error: str = ""):
        """Log Redis connection events"""
        self.log_change_event("redis", {
            "operation": operation,
            "success": success,
            "user_id": user_id,
            "error": error
        })

# Usage throughout the application
auth_logger = ChangeLogger("authentication")
validation_logger = ChangeLogger("input_validation")
redis_logger = ChangeLogger("redis_connections")
```

### Performance Monitoring
```python
# app/utils/performance_monitor.py - NEW FILE
import time
import asyncio
from typing import Dict, List
from collections import defaultdict, deque

class PerformanceMonitor:
    """Monitor performance during Week 1 changes"""
    
    def __init__(self):
        self.metrics: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self.start_time = time.time()
    
    def record_metric(self, metric_name: str, value: float):
        """Record a performance metric"""
        timestamp = time.time()
        self.metrics[metric_name].append({
            "timestamp": timestamp,
            "value": value
        })
    
    def record_duration(self, operation: str, duration: float):
        """Record operation duration"""
        self.record_metric(f"{operation}_duration_ms", duration * 1000)
    
    def get_averages(self) -> Dict[str, float]:
        """Get average values for all metrics"""
        averages = {}
        for metric_name, values in self.metrics.items():
            if values:
                avg = sum(v["value"] for v in values) / len(values)
                averages[metric_name] = round(avg, 2)
        return averages
    
    async def monitoring_context(self, operation: str):
        """Context manager for timing operations"""
        start_time = time.time()
        try:
            yield
        finally:
            duration = time.time() - start_time
            self.record_duration(operation, duration)

# Global performance monitor
perf_monitor = PerformanceMonitor()

# Usage in WebSocket operations
async def handle_message_with_monitoring(user_id: str, data: dict):
    async with perf_monitor.monitoring_context("websocket_message_handling"):
        # ... existing message handling logic ...
        pass
```

## 4. Integration Points Validation

### OTPLess → JWT → WebSocket Flow
```python
# Integration test for complete auth flow
async def test_complete_auth_flow():
    """Test OTPLess verification → JWT issuance → WebSocket connection"""
    
    # Step 1: Send OTP
    send_response = await send_otp("+1234567890")
    assert send_response["success"] is True
    order_id = send_response["order_id"]
    
    # Step 2: Verify OTP and get JWT
    verify_response = await verify_otp("+1234567890", "1234", order_id)
    assert verify_response["success"] is True
    jwt_token = verify_response["jwt_token"]
    
    # Step 3: Connect to WebSocket with JWT
    uri = f"ws://localhost:8000/api/ws/assistant/+1234567890?token={jwt_token}"
    async with websockets.connect(uri) as websocket:
        await websocket.send(json.dumps({"question": "Test with JWT"}))
        response = await websocket.recv()
        assert "reply" in json.loads(response)["data"]
    
    print("✅ Complete auth flow integration test passed")
```

### Redis Connection State Preservation
```python
# Validate Redis preserves connection state during migration
async def test_redis_state_preservation():
    """Test connection state preservation during singleton → Redis migration"""
    
    # Step 1: Establish connections with singleton
    os.environ["USE_REDIS_CONNECTIONS"] = "false"
    connection_manager = get_connection_manager()
    
    # Create mock connections
    mock_connections = {}
    for i in range(10):
        user_id = f"migration_user_{i}"
        # Simulate connection
        mock_connections[user_id] = f"websocket_mock_{i}"
    
    # Step 2: Migrate to Redis
    os.environ["USE_REDIS_CONNECTIONS"] = "true"
    redis_manager = ConnectionManager()  # New instance with Redis
    
    # Step 3: Validate state transfer
    for user_id in mock_connections:
        # Simulate connection restoration
        connection_info = await redis_manager.redis_store.get_connection_info(user_id)
        assert connection_info is not None
    
    print("✅ Redis state preservation test passed")
```

### Chart Flow Preservation
```python
# Validate bootstrap.py → interpreters → OpenAI flow unchanged
async def test_chart_flow_preservation():
    """Test that chart interpretation flow remains intact"""
    
    # Step 1: Initialize session (bootstrap.py)
    session_data = await initialize_session("test_user")
    assert "user" in session_data
    assert "interpretations" in session_data
    
    # Step 2: Verify transit computation (1 per session)
    transit_computed = False
    for chart_type, interpretation in session_data["interpretations"].items():
        if chart_type == "transit":
            transit_computed = True
            assert len(interpretation) > 0
    
    # Step 3: Verify OpenAI integration (500-token limit)
    response = await start_assistant_thread_with_chart_context(
        user_id="test_user",
        question="Test question",
        full_interpreted_context=session_data["interpretations"]
    )
    
    assert response is not None
    assert "assistant_response" in response
    
    print("✅ Chart flow preservation test passed")
```

## 5. Success Criteria and Validation

### Phase 1 Success Criteria (Authentication)
- [ ] JWT tokens issued after successful OTPLess verification
- [ ] WebSocket connections require valid JWT when REQUIRE_WS_AUTH=true
- [ ] Invalid/expired tokens rejected with proper error codes
- [ ] Backward compatibility maintained with REQUIRE_WS_AUTH=false
- [ ] No impact on existing OTPLess send/verify functionality

### Phase 2 Success Criteria (Input Validation)
- [ ] Message fallback logic preserved (question → message)
- [ ] Input validation rejects malformed messages gracefully
- [ ] Valid message formats continue to work
- [ ] Error responses are user-friendly and actionable
- [ ] Performance impact minimal (<5ms validation overhead)

### Phase 3 Success Criteria (Redis Migration)
- [ ] Connection metadata stored in Redis with 30-minute TTL
- [ ] Local WebSocket objects maintained for same-process communication
- [ ] Graceful degradation when Redis unavailable
- [ ] No connection loss during migration deployment
- [ ] Memory usage stable or improved compared to singleton

### Phase 4 Success Criteria (Docker)
- [ ] All services start successfully with docker-compose up
- [ ] Environment variables correctly injected from .env file
- [ ] Health checks passing for app, postgres, redis
- [ ] No hardcoded credentials in final image
- [ ] WebSocket functionality working through Docker network

### Overall Integration Success Criteria
- [ ] Complete auth flow: OTPLess → JWT → WebSocket working
- [ ] Chart interpretation flow unchanged: bootstrap → interpreters → OpenAI
- [ ] Performance targets met: <100ms response time for 100 concurrent connections
- [ ] Error handling improved without breaking existing functionality
- [ ] Monitoring and logging provide visibility into all changes

## 6. Timeline and Dependencies

### Week 1 Schedule
```
Day 1: Authentication Integration (Phase 1)
- JWT utilities and configuration
- OTPLess JWT extension
- WebSocket auth dependency

Day 2: Authentication Testing and Validation
- Manual JWT flow testing
- Integration with existing OTPLess
- Feature flag validation

Day 3: Input Validation Implementation (Phase 2)
- Pydantic models for WebSocket messages
- Validation integration in WebSocket route
- Error handling and user feedback

Day 4: Input Validation Testing
- Message format validation testing
- Backward compatibility verification
- Performance impact measurement

Day 5: Redis Connection Management (Phase 3)
- Redis connection store implementation
- Connection manager refactoring
- Migration testing scripts

Day 6: Redis Testing and Validation
- Connection state preservation
- TTL and cleanup testing
- Load testing with Redis backing

Day 7: Docker Infrastructure (Phase 4)
- Dockerfile and docker-compose creation
- Environment variable alignment
- Full stack testing

Weekend: Integration Testing and Documentation
- End-to-end flow validation
- Performance monitoring analysis
- Documentation updates
```

### Dependencies and Prerequisites
- [ ] Local development environment setup (Python 3.12, Docker)
- [ ] GCP Secret Manager access for OTPLess credentials
- [ ] Local PostgreSQL and Redis instances for testing
- [ ] Mock services for Astro Engine and OpenAI
- [ ] Backup repository state and rollback procedures

### Risk Checkpoints
- **Day 2**: Authentication integration checkpoint - validate JWT flow before proceeding
- **Day 4**: Input validation checkpoint - ensure no message rejection issues
- **Day 6**: Redis migration checkpoint - validate connection preservation
- **Day 7**: Docker integration checkpoint - full stack functional testing

---

**Change Plan Status**: Ready for implementation
**Risk Level**: Managed through feature flags and rollback procedures
**Success Criteria**: Defined and measurable for each phase
**Timeline**: 7 days with built-in checkpoints and validation steps
