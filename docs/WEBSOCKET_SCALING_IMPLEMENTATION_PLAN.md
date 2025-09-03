# WebSocket Scaling Implementation Plan
## Goal: Support 10,000 Concurrent Users with Authentication, Validation, and Redis

### 🎯 **Overall Objective**
Implement WebSocket scaling fixes (authentication, input validation, singleton removal, Docker setup) to support 10,000 concurrent users, ensuring:
- **Security**: No impersonation, JWT authentication 
- **Scalability**: No shared state corruption, Redis-backed connections
- **Performance**: <50ms WebSocket latency, <5s responses, <1% error rate

### 📋 **Prerequisites Completed**
✅ **RISK-009 MITIGATED**: Hardcoded DB password removed from client.py:37, config.py:26  
✅ **Database Connection**: Working with real user data (user_id: 4bb66ab8-a7c2-4859-b4b2-ce088fe54105)  
✅ **AI Responses**: Full astrology readings generating successfully  
✅ **Environment**: Python 3.13.6, venv setup, all dependencies installed  

---

## 🚀 **PHASE 1: Authentication Integration (2–3 Days)**
**Priority**: CRITICAL - Addresses RISK-001 (no WebSocket auth)

### **Purpose**
Secure WebSocket endpoint (`/ws/assistant/{user_id}` in `websockets.py:8-18`) with JWT authentication, integrating with OTPLess to prevent unauthorized access to sensitive chart data (~2.3MB interpreted_charts JSONB).

### **Actions**

#### **1.1 JWT Configuration**
**File**: `app/core/config.py` (around line 88)
```python
# Add these environment variables
JWT_SECRET: str = os.getenv("JWT_SECRET")  # Required - no fallback
JWT_ALGORITHM: str = "HS256"
JWT_EXPIRATION_HOURS: int = int(os.getenv("JWT_EXPIRATION_HOURS", "24"))
REQUIRE_WS_AUTH: bool = os.getenv("REQUIRE_WS_AUTH", "false").lower() == "true"
```

**GCP Secret Management**:
```bash
# Store JWT secret securely
openssl rand -base64 32 > jwt_secret.txt
gcloud secrets create JWT_SECRET --data-file=jwt_secret.txt
```

**Verification**: 
```bash
cd C:/Users/somur/OneDrive/Desktop/Astroratan/astro-ratan-v02
C:/Users/somur/OneDrive/Desktop/Astroratan/astro-ratan-v02/venv/Scripts/python.exe -c "
import os
from app.core.config import settings
print(f'JWT_SECRET loaded: {bool(settings.JWT_SECRET)}')
"
```

#### **1.2 JWT Utilities**
**File**: `app/utils/jwt_handler.py` (NEW)
```python
from datetime import datetime, timedelta
from jose import JWTError, jwt
from app.core.config import settings

def create_jwt_token(user_id: str) -> str:
    """Create JWT token for user"""
    payload = {
        "user_id": user_id,
        "exp": datetime.utcnow() + timedelta(hours=settings.JWT_EXPIRATION_HOURS),
        "iat": datetime.utcnow()
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

def verify_jwt_token(token: str) -> str:
    """Verify JWT token and return user_id"""
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        user_id = payload.get("user_id")
        if not user_id:
            raise ValueError("Invalid token: no user_id")
        return user_id
    except JWTError as e:
        raise ValueError(f"Invalid token: {str(e)}")
```

**Dependencies**:
```bash
pip install python-jose[cryptography]
```

**Verification**:
```bash
C:/Users/somur/OneDrive/Desktop/Astroratan/astro-ratan-v02/venv/Scripts/python.exe -c "
from app.utils.jwt_handler import create_jwt_token, verify_jwt_token
token = create_jwt_token('test-user')
print(f'Token created: {token[:50]}...')
user_id = verify_jwt_token(token)
print(f'User verified: {user_id}')
"
```

#### **1.3 OTPLess JWT Extension**
**File**: `app/api/routes/auth.py` (around line 150, verify_otp function)

**Before**:
```python
# Existing logic unchanged
if response.status_code == 200:
    return VerifyOtpResponse(success=True, message="OTP verified successfully")
```

**After**:
```python
# Add JWT token generation
if response.status_code == 200:
    from app.utils.jwt_handler import create_jwt_token
    jwt_token = create_jwt_token(request.phone_number)  # Use phone as user_id temporarily
    return VerifyOtpResponse(
        success=True, 
        message="OTP verified successfully",
        jwt_token=jwt_token
    )
```

**File**: `app/api/models/auth.py` (update VerifyOtpResponse)
```python
class VerifyOtpResponse(BaseModel):
    success: bool
    message: str
    jwt_token: Optional[str] = None  # Add this field
```

**Verification**:
```bash
# Test OTPLess flow via Postman
curl -X POST "http://localhost:8000/send-otp" \
  -H "Content-Type: application/json" \
  -d '{"phone_number": "+1234567890"}'

curl -X POST "http://localhost:8000/verify-otp" \
  -H "Content-Type: application/json" \
  -d '{"phone_number": "+1234567890", "otp": "1234", "order_id": "test-order"}'
# Expect: {"success": true, "message": "...", "jwt_token": "eyJ..."}
```

#### **1.4 WebSocket Authentication Dependency**
**File**: `app/api/dependencies.py` (around line 76, NEW or ADD)
```python
from fastapi import HTTPException, Query
from app.utils.jwt_handler import verify_jwt_token
from app.core.config import settings

def validate_websocket_auth(token: str, user_id: str) -> str:
    """Validate WebSocket authentication"""
    if not settings.REQUIRE_WS_AUTH:
        return user_id  # Skip auth if disabled
    
    if not token:
        raise HTTPException(status_code=401, detail="Token required")
    
    try:
        jwt_user_id = verify_jwt_token(token)
        if jwt_user_id != user_id:
            raise HTTPException(status_code=401, detail="Token user_id mismatch")
        return jwt_user_id
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))
```

**Verification**:
```bash
C:/Users/somur/OneDrive/Desktop/Astroratan/astro-ratan-v02/venv/Scripts/python.exe -c "
from app.api.dependencies import validate_websocket_auth
from app.utils.jwt_handler import create_jwt_token
token = create_jwt_token('test-user')
result = validate_websocket_auth(token, 'test-user')
print(f'Auth validated: {result}')
"
```

#### **1.5 WebSocket Route Modification**
**File**: `app/api/routes/websockets.py:8-18`

**Before**:
```python
@router.websocket("/ws/assistant/{user_id}")
async def assistant_websocket(websocket: WebSocket, user_id: str):
```

**After**:
```python
from fastapi import Depends, Query
from app.api.dependencies import validate_websocket_auth
from app.core.config import settings

@router.websocket("/ws/assistant/{user_id}")
async def assistant_websocket(
    websocket: WebSocket, 
    user_id: str,
    token: Optional[str] = Query(None)
):
    # Authentication check
    if settings.REQUIRE_WS_AUTH:
        if not token:
            await websocket.close(code=4001)  # WS_1008_POLICY_VIOLATION
            return
        try:
            validate_websocket_auth(token, user_id)
        except HTTPException:
            await websocket.close(code=4001)
            return
    
    # Existing logic unchanged
    await websocket.accept()
    await connection_manager.connect(websocket, user_id)
    # ... rest of existing code
```

### **Testing Phase 1**

#### **Manual Tests**
**TC-006 (OTPLess Flow)**:
```bash
# 1. Send OTP
curl -X POST "http://localhost:8000/send-otp" \
  -H "Content-Type: application/json" \
  -d '{"phone_number": "+1234567890"}'

# 2. Verify OTP (expect jwt_token in response)
curl -X POST "http://localhost:8000/verify-otp" \
  -H "Content-Type: application/json" \
  -d '{"phone_number": "+1234567890", "otp": "1234", "order_id": "test-order"}'
```

**TC-004 (JWT Authentication)**:
```bash
# Connect with valid token via Postman WebSocket
ws://localhost:8000/api/ws/assistant/test-user-123?token=<jwt_token>
# Send: {"question": "Career outlook?"}
# Expect: Astrology response

# Connect with invalid token
ws://localhost:8000/api/ws/assistant/test-user-123?token=invalid.jwt
# Expect: Connection closed with code 4001
```

#### **Success Criteria**
- ✅ Valid JWT tokens allow connection and receive replies
- ✅ Invalid/expired tokens rejected with code 4001
- ✅ `REQUIRE_WS_AUTH=false` maintains backward compatibility
- ✅ OTPLess flow unchanged (/send-otp, /verify-otp)
- ✅ <1% error rate, <100ms latency for 10-50 concurrent connections

#### **Risk Mitigation**
**RISK-001 (Critical)**: Breaks existing clients without token support
- **Mitigation**: Set `REQUIRE_WS_AUTH=false` initially in .env
- **Rollback**: `export REQUIRE_WS_AUTH=false; docker-compose restart app`

---

## 🛡️ **PHASE 2: Input Validation (2 Days)**
**Priority**: HIGH - Addresses RISK-003 (no input validation)

### **Purpose**
Add Pydantic validation to `websockets.py:14` to prevent DoS/injection, preserving fallback logic (`message_handler.py:31-34`) for Vedic questions.

### **Actions**

#### **2.1 WebSocket Input Model**
**File**: `app/api/models/websocket.py` (NEW)
```python
from pydantic import BaseModel, validator, root_validator
from typing import Optional

class WebSocketInputMessage(BaseModel):
    question: Optional[str] = None
    message: Optional[str] = None  # Fallback field
    thread_id: Optional[str] = None
    conversation_id: Optional[str] = None
    
    @validator('question', 'message', allow_reuse=True)
    def validate_text_length(cls, v):
        if v and len(v) > 2000:
            raise ValueError('Text must be <= 2000 characters')
        return v
    
    @validator('thread_id', 'conversation_id', allow_reuse=True)
    def validate_id_length(cls, v):
        if v and len(v) > 100:
            raise ValueError('ID must be <= 100 characters')
        return v
    
    @root_validator
    def validate_message_or_question(cls, values):
        question = values.get('question')
        message = values.get('message')
        if not question and not message:
            raise ValueError('Either question or message is required')
        return values

class WebSocketOutputMessage(BaseModel):
    type: str  # "assistant_response", "error", etc.
    data: dict
```

#### **2.2 WebSocket Route Update**
**File**: `app/api/routes/websockets.py:14-15`

**Before**:
```python
data = await websocket.receive_json()
await handler.handle_message(websocket, user_id, data)
```

**After**:
```python
from app.api.models.websocket import WebSocketInputMessage, WebSocketOutputMessage
from app.core.config import settings
from pydantic import ValidationError

try:
    raw_data = await websocket.receive_json()
    
    # Apply validation if enabled
    if settings.ENABLE_INPUT_VALIDATION:
        validated_message = WebSocketInputMessage(**raw_data)
        data = validated_message.dict()
    else:
        data = raw_data
    
    await handler.handle_message(websocket, user_id, data)
    
except ValidationError as e:
    error_response = WebSocketOutputMessage(
        type="error",
        data={
            "code": "validation_error",
            "detail": str(e)
        }
    )
    await websocket.send_json(error_response.dict())
```

#### **2.3 Configuration Update**
**File**: `app/core/config.py`
```python
# Add feature flag
ENABLE_INPUT_VALIDATION: bool = os.getenv("ENABLE_INPUT_VALIDATION", "false").lower() == "true"
```

### **Testing Phase 2**

**TC-005 (Input Validation)**:
```bash
# Valid message (300 chars)
{"question": "What does my birth chart say about career opportunities and timing for the next year?"}

# Invalid - too long (>2000 chars)
{"question": "x" * 2500}
# Expect: {"type": "error", "data": {"code": "validation_error", "detail": "..."}}

# Invalid - empty
{"invalid_field": "data"}
# Expect: validation error

# Fallback test
{"message": "Love life predictions?"}
# Expect: Normal astrology response
```

**Success Criteria**:
- ✅ Valid messages process with replies
- ✅ Invalid messages reject with clear errors
- ✅ Fallback logic preserved (question/message)
- ✅ <5ms validation overhead
- ✅ <1% error rate

---

## 🔄 **PHASE 3: Redis Connection Management (2 Days)**
**Priority**: HIGH - Addresses RISK-002 (shared state corruption)

### **Purpose**
Replace singleton ConnectionManager with Redis-backed state to eliminate shared state risks, enabling 10k connections without corruption.

### **Actions**

#### **3.1 Redis Integration**
**File**: `app/services/websocket/connection_manager.py:15-86`

**Before** (Singleton):
```python
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
```

**After** (Redis-backed):
```python
import redis
import json
import time
import os
from typing import Dict, Optional

class ConnectionManager:
    def __init__(self):
        self.redis_client = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))
        self.local_connections: Dict[str, WebSocket] = {}  # Process-local
        self.memory_fallback: Dict[str, dict] = {}  # Fallback if Redis fails
        
    async def connect(self, websocket: WebSocket, user_id: str):
        # Store locally
        self.local_connections[user_id] = websocket
        
        # Store in Redis with TTL
        if settings.USE_REDIS_CONNECTIONS:
            try:
                connection_data = {
                    "connection_id": f"{user_id}_{id(websocket)}",
                    "connected_at": time.time(),
                    "process_id": os.getpid()
                }
                self.redis_client.hset("ws_connections", user_id, json.dumps(connection_data))
                self.redis_client.expire("ws_connections", 1800)  # 30 min TTL
            except Exception as e:
                # Fallback to memory
                self.memory_fallback[user_id] = connection_data
                logger.warning(f"Redis failed, using memory fallback: {e}")
    
    async def disconnect(self, user_id: str):
        # Remove locally
        self.local_connections.pop(user_id, None)
        
        # Remove from Redis
        if settings.USE_REDIS_CONNECTIONS:
            try:
                self.redis_client.hdel("ws_connections", user_id)
            except Exception:
                self.memory_fallback.pop(user_id, None)
```

#### **3.2 Dependencies Update**
**File**: `app/api/routes/websockets.py:10`

**Before**:
```python
connection_manager = ConnectionManager()  # Singleton
```

**After**:
```python
from fastapi import Depends

def get_connection_manager() -> ConnectionManager:
    return ConnectionManager()

@router.websocket("/ws/assistant/{user_id}")
async def assistant_websocket(
    websocket: WebSocket, 
    user_id: str,
    token: Optional[str] = Query(None),
    connection_manager: ConnectionManager = Depends(get_connection_manager)
):
```

#### **3.3 Configuration**
**File**: `app/core/config.py`
```python
USE_REDIS_CONNECTIONS: bool = os.getenv("USE_REDIS_CONNECTIONS", "false").lower() == "true"
REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
```

**Dependencies**:
```bash
pip install redis
```

### **Testing Phase 3**

**TC-007 (Redis State Preservation)**:
```bash
# Start Redis
docker run -d -p 6379:6379 redis:7-alpine

# Connect 50-100 clients via Postman with JWTs
# Check Redis storage
redis-cli HGETALL ws_connections

# Test TTL
redis-cli TTL ws_connections

# Test fallback (stop Redis)
docker stop <redis_container>
# Expect: Connections use memory_fallback
```

**Success Criteria**:
- ✅ Connections stored in Redis with TTL
- ✅ Fallback to memory when Redis fails
- ✅ Zero connection loss during migration
- ✅ Memory stable (<600KB/connection)

---

## 🐳 **PHASE 4: Docker Infrastructure (1–2 Days)**
**Priority**: MEDIUM - Production deployment preparation

### **Purpose**
Create production-ready containers for local/staging testing of 10k users.

### **Actions**

#### **4.1 Dockerfile**
**File**: `Dockerfile` (NEW, root directory)
```dockerfile
FROM python:3.12-slim

# Security: non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Install dependencies
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install python-jose[cryptography] redis pybreaker gunicorn

# Copy application
COPY . .
RUN chown -R appuser:appuser /app
USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

# Run with Gunicorn
CMD ["gunicorn", "main:app", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8000"]
```

#### **4.2 Docker Compose**
**File**: `docker-compose.yml` (NEW, root directory)
```yaml
version: '3.8'

services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DB_HOST=postgres
      - DB_PORT=5432
      - DB_NAME=postgres
      - DB_USER=${DB_USER}
      - DB_PASSWORD=${DB_PASSWORD}
      - REDIS_URL=redis://redis:6379/0
      - JWT_SECRET=${JWT_SECRET}
      - CLIENT_ID_OTP=${CLIENT_ID_OTP}
      - CLIENT_SECRET_OTP=${CLIENT_SECRET_OTP}
      - REQUIRE_WS_AUTH=false
      - USE_REDIS_CONNECTIONS=true
      - ENABLE_INPUT_VALIDATION=true
    depends_on:
      - postgres
      - redis
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  postgres:
    image: postgres:15-alpine
    ports:
      - "5432:5432"
    environment:
      - POSTGRES_DB=postgres
      - POSTGRES_USER=${DB_USER}
      - POSTGRES_PASSWORD=${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    command: redis-server --maxmemory 256mb --maxmemory-policy allkeys-lru

volumes:
  postgres_data:
```

#### **4.3 Health Check Enhancement**
**File**: `app/api/routes/health.py`
```python
from fastapi import APIRouter
import redis
from app.services.supabase.client import PostgresClient
from app.core.config import settings

router = APIRouter()

@router.get("/health/detailed")
async def detailed_health():
    health_status = {
        "overall_status": "healthy",
        "components": {}
    }
    
    # Database check
    try:
        client = PostgresClient()
        await client.initialize()
        await client.fetch("SELECT 1")
        await client.close()
        health_status["components"]["database"] = "healthy"
    except Exception as e:
        health_status["components"]["database"] = f"unhealthy: {str(e)}"
        health_status["overall_status"] = "unhealthy"
    
    # Redis check
    try:
        redis_client = redis.Redis.from_url(settings.REDIS_URL)
        redis_client.ping()
        health_status["components"]["redis"] = "healthy"
    except Exception as e:
        health_status["components"]["redis"] = f"unhealthy: {str(e)}"
        health_status["overall_status"] = "unhealthy"
    
    # WebSocket metrics
    health_status["components"]["websockets"] = {
        "active_connections": len(getattr(connection_manager, 'local_connections', {})),
        "redis_enabled": settings.USE_REDIS_CONNECTIONS
    }
    
    return health_status
```

### **Testing Phase 4**

```bash
# Build and run
docker-compose up --build

# Health check
curl -f http://localhost:8000/health/detailed
# Expect: {"overall_status": "healthy", "components": {...}}

# WebSocket test
# Connect with JWT via Postman to ws://localhost:8000/api/ws/assistant/test-user?token=<jwt>
# Send: {"question": "Career outlook?"}
# Expect: Astrology response
```

---

## 🚀 **STAGING DEPLOYMENT & 10k USER TESTING (2–3 Days)**

### **Purpose**
Deploy to GCP GKE and validate 10k users with Artillery load testing.

### **GKE Deployment**
```bash
# Create cluster
gcloud container clusters create astro-ratan \
  --machine-type=n2-standard-16 \
  --num-nodes=10 \
  --enable-autoscaling \
  --min-nodes=5 \
  --max-nodes=20

# Deploy application
kubectl apply -f k8s-manifests/
```

### **Load Testing with Artillery**
**File**: `load-test.yml`
```yaml
config:
  target: 'wss://astro-ratan-staging.example.com'
  phases:
    - duration: 60
      arrivalRate: 100
      rampTo: 10000
  environments:
    staging:
      target: 'wss://your-staging-domain.com'

scenarios:
  - name: "WebSocket Astrology Session"
    weight: 100
    engine: ws
    flow:
      - connect:
          url: "/api/ws/assistant/{{ $uuid() }}?token={{ jwt_token }}"
      - send:
          data: '{"question": "What does my career look like?"}'
      - wait: 5
      - think: 2
```

**Run Load Test**:
```bash
artillery run --environment staging load-test.yml
```

### **Success Metrics**
- ✅ **Latency**: <50ms WebSocket (P95)
- ✅ **Errors**: <1% failure rate
- ✅ **Throughput**: 1,000+ QPS
- ✅ **Connections**: 10,000 concurrent users
- ✅ **Memory**: ~6GB total (~600KB per connection)
- ✅ **CPU**: <80% utilization

---

## 📊 **TESTING SUMMARY**

### **Per-Phase Testing**
| Phase | Test Cases | Success Criteria | Rollback Method |
|-------|------------|------------------|-----------------|
| **Phase 1** | TC-004, TC-006 | Valid/invalid tokens, OTPLess flow | `REQUIRE_WS_AUTH=false` |
| **Phase 2** | TC-005, TC-002 | Message validation, fallback preserved | `ENABLE_INPUT_VALIDATION=false` |
| **Phase 3** | TC-003, TC-007 | Redis storage, fallback works | `USE_REDIS_CONNECTIONS=false` |
| **Phase 4** | Health checks | Stack runs, no hardcodes | Revert Dockerfile |
| **Staging** | TC-001-TC-008 | 10k users, <50ms latency | Scale down pods |

### **Critical Test Cases**
- **TC-001**: Basic WebSocket connection → reply
- **TC-002**: Fallback logic (question/message) → reply  
- **TC-003**: 100 concurrent connections → 100% success
- **TC-004**: JWT valid/invalid → reply/4001
- **TC-005**: Input validation → reply/error
- **TC-006**: OTPLess → JWT → WebSocket → reply
- **TC-007**: Redis storage/TTL → no connection loss
- **TC-008**: Artillery 10k load test → metrics met

---

## 🎯 **RISK MITIGATION MATRIX**

| Risk ID | Description | Probability | Impact | Mitigation | Rollback |
|---------|-------------|-------------|---------|------------|----------|
| **RISK-001** | Auth breaks existing clients | Medium | High | `REQUIRE_WS_AUTH=false` initially | Environment variable |
| **RISK-002** | Connection loss during Redis migration | Low | Critical | Memory fallback, gradual migration | `USE_REDIS_CONNECTIONS=false` |
| **RISK-003** | Validation rejects valid messages | Medium | High | Preserve fallback logic | `ENABLE_INPUT_VALIDATION=false` |
| **RISK-004** | Docker hardcodes credentials | Low | High | Environment variables only | Revert Dockerfile |
| **RISK-005** | OTPLess flow breaks | Low | Medium | Test separately, preserve logic | Revert auth.py |
| **RISK-006** | Redis failure | Medium | Medium | Circuit breaker, memory fallback | Automatic fallback |
| **RISK-007** | Environment mismatch | Medium | Low | Validate .env against GCP | Fix configuration |
| **RISK-008** | Performance degradation | High | High | Monitor metrics, scale pods | Reduce load, revert |

---

## 📝 **IMPLEMENTATION TRACKING**

### **Current Status**
✅ **Prerequisites**: RISK-009 mitigated, database working, user data verified  
🔄 **Next**: Phase 1 - Authentication Integration  

### **Timeline**
- **Week 1 Days 1-3**: Phase 1 (Authentication)
- **Week 1 Days 4-5**: Phase 2 (Validation)  
- **Week 1 Days 6-7**: Phase 3 (Redis)
- **Week 2 Days 1-2**: Phase 4 (Docker)
- **Week 2 Days 3-5**: Staging & Load Testing

### **Documentation Updates**
Each phase completion requires:
- ✅ Update `week1_validation_log.md`
- ✅ Update `CHANGELOG.md`
- ✅ Git commit with descriptive message
- ✅ Testing results documentation

---

## 🛠️ **TOOLS & ENVIRONMENT**

### **Development**
- **IDE**: VS Code
- **Python**: 3.13.6 (venv)
- **Database**: PostgreSQL (Supabase)
- **Cache**: Redis
- **Testing**: Postman, pytest, Artillery

### **Production**
- **Platform**: GCP GKE
- **Monitoring**: Prometheus/Grafana
- **Secrets**: GCP Secret Manager
- **Load Balancer**: NGINX Ingress

### **Dependencies**
```bash
pip install python-jose[cryptography] redis pybreaker gunicorn pydantic
```

---

## 🎯 **SUCCESS DEFINITION**

### **Functional Requirements Met**
✅ JWT authentication protects WebSocket endpoints  
✅ Input validation prevents malicious payloads  
✅ Redis eliminates shared state corruption  
✅ Docker enables scalable deployment  
✅ OTPLess integration preserved  
✅ Vedic astrology flows intact  

### **Performance Requirements Met**
✅ 10,000 concurrent WebSocket connections  
✅ <50ms WebSocket latency (P95)  
✅ <5s astrology response time  
✅ <1% error rate  
✅ 99.99% uptime  

### **Security Requirements Met**
✅ No unauthorized access to chart data  
✅ No credential exposure (post-RISK-009)  
✅ Input validation prevents injection  
✅ JWT tokens expire appropriately  

---

**This document serves as the definitive implementation guide. Each phase must be completed and tested before proceeding to the next.**
