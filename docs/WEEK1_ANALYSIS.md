# Week 1 Analysis - Dependency Map Validation & Change Plan

## 1. Validated Dependency Map

### ✅ WebSocket Flow Confirmation
**Chain Verified**: `websockets.py:8-18` → `connection_manager.py:15-86` → `message_handler.py:23-199` → `bootstrap.py:1-100` → `astrology_assistant.py:1-50`

```
websockets.py:8     @router.websocket("/ws/assistant/{user_id}")
websockets.py:10    connection_manager = get_connection_manager()  # Singleton
websockets.py:12    handler = message_handler.get_message_handler()  # Singleton
websockets.py:15    data = await websocket.receive_json()  # NO VALIDATION
websockets.py:16    await handler.handle_message(user_id, data)

connection_manager.py:15  async def connect(self, websocket: WebSocket, user_id: str)
connection_manager.py:18  self.active_connections[user_id] = websocket  # In-memory dict

message_handler.py:27     async def handle_message(self, user_id: str, message_data: Dict[str, Any])
message_handler.py:31     question = message_data.get("question")  # Basic extraction, no validation
message_handler.py:50     session_data = await initialize_session(user_id)

bootstrap.py:15           async def initialize_session(user_id: str)
bootstrap.py:48           stored_result = await interpreted_charts_service.get_interpretation()
bootstrap.py:73           return {"user": user_profile, "interpretations": stored_interpretations}

astrology_assistant.py:450+ OpenAI API calls with 500-token limit
```

### ✅ Auth Flow Confirmation
**Current State**: `auth.py:40-82` (OTPLess send/verify OTP) → NO INTEGRATION with WebSockets

```
auth.py:56    async def send_otp(request: SendOtpRequest)
auth.py:72    headers = {"clientId": settings.CLIENT_ID_OTP, "clientSecret": settings.CLIENT_SECRET_OTP}
auth.py:84    response = await client.post(url, json=payload, headers=headers)

config.py:52  CLIENT_ID_OTP: str = os.getenv("CLIENT_ID_OTP", "")  # Environment vars only
config.py:53  CLIENT_SECRET_OTP: str = os.getenv("CLIENT_SECRET_OTP", "")
config.py:54  APP_ID_OTP: str = os.getenv("APP_ID_OTP", "")

❌ GAP: websockets.py:8 has NO auth parameter or JWT validation
❌ GAP: No JWT issuance post-OTPLess verification
```

### ✅ Data/External Dependencies Confirmation
**Database (PostgreSQL/Supabase)**:
```
client.py:45  min_size=1, max_size=4  # Pool confirmed: max=4 connections
client.py:29  db_host = "aws-0-ap-southeast-1.pooler.supabase.com"  # HARDCODED (not env)
client.py:32  db_password = "dLDSBaISFVGVAnvD"  # HARDCODED (security risk)
```

**Redis Cache**:
```
config.py:57  REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
config.py:61  CACHE_TTL_TRANSIT: int = int(os.getenv("CACHE_TTL_TRANSIT", "3600"))  # 1 hour TTL confirmed
```

**OpenAI**:
```
config.py:48  MAX_CHART_TOKENS: int = int(os.getenv("MAX_CHART_TOKENS", "500"))  # 500-token limit confirmed
llm_client.py OpenAI model: gpt-4o-mini
```

**Astro Engine**:
```
config.py:42  ASTRO_ENGINE_URL: str = os.getenv("ASTRO_ENGINE_URL", "")
config.py:43  ASTRO_ENGINE_API_KEY: str = os.getenv("ASTRO_ENGINE_API_KEY", "")
```

## 2. Refined Modification Points

### 🔴 Priority 1: Authentication Integration
**Target**: `websockets.py:8` - Add JWT middleware with OTPLess integration

**Required Files**:
```python
# websockets.py:8 modification
@router.websocket("/ws/assistant/{user_id}")
async def assistant_websocket(
    websocket: WebSocket, 
    user_id: str,
    token: str = Query(...)  # NEW: JWT token parameter
):
    # NEW: Validate JWT before connection
    await validate_websocket_auth(token, user_id)
    connection_manager = get_connection_manager()
    await connection_manager.connect(websocket, user_id)

# dependencies.py:76+ NEW function
async def validate_websocket_auth(token: str, user_id: str):
    """Validate JWT token for WebSocket connection"""
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=["HS256"])
        if payload.get("user_id") != user_id:
            raise HTTPException(401, "Token user_id mismatch")
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid token")

# auth.py:120+ NEW function (post-OTP verification)
async def issue_jwt_token(user_id: str) -> str:
    """Issue JWT token after successful OTP verification"""
    payload = {
        "user_id": user_id,
        "exp": datetime.utcnow() + timedelta(hours=24),
        "iat": datetime.utcnow()
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")
```

### 🔴 Priority 2: Singleton Pattern Elimination
**Target**: `connection_manager.py:15` & `message_handler.py:23` - Replace with Redis-backed storage

**Redis Schema for WebSocket connections**:
```python
# connection_manager.py:25+ NEW Redis integration
class ConnectionManager:
    def __init__(self, redis_client):
        self.redis_client = redis_client
        self.local_connections: Dict[str, WebSocket] = {}  # Local process connections only
    
    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        
        # Store locally for this process
        self.local_connections[user_id] = websocket
        
        # Store in Redis with TTL (HSET for user metadata, TTL 30min)
        connection_id = f"{user_id}_{id(websocket)}"
        await self.redis_client.hset(
            "ws_connections", 
            user_id, 
            json.dumps({
                "connection_id": connection_id,
                "connected_at": time.time(),
                "process_id": os.getpid()
            })
        )
        await self.redis_client.expire("ws_connections", 1800)  # 30min TTL
```

### 🔴 Priority 3: Input Validation
**Target**: `websockets.py:14` - Add Pydantic validation using conversation.py model

**Current conversation.py model needs adaptation**:
```python
# NEW: app/api/models/websocket.py (adapted from conversation.py:76-83)
class WebSocketInputMessage(BaseModel):
    """Input message validation for WebSocket"""
    question: Optional[str] = Field(None, min_length=1, max_length=2000)
    message: Optional[str] = Field(None, min_length=1, max_length=2000)  # Fallback field
    thread_id: Optional[str] = Field(None, max_length=100)
    conversation_id: Optional[str] = Field(None, max_length=100)
    
    @validator('question', 'message')
    def at_least_one_message(cls, v, values):
        if not v and not values.get('question') and not values.get('message'):
            raise ValueError('Either question or message must be provided')
        return v

# websockets.py:14 modification
data = await websocket.receive_json()
try:
    validated_message = WebSocketInputMessage(**data)
    # Use validated data - preserve fallback logic from message_handler.py:31-34
    question = validated_message.question or validated_message.message
    await handler.handle_message(user_id, validated_message.dict())
except ValidationError as e:
    await websocket.send_json({"error": "Invalid message format", "details": str(e)})
    continue
```

### 🔴 Priority 4: Docker Infrastructure
**Target**: Empty `Dockerfile` and `docker-compose.yml`

**Dependencies from requirements.txt**:
- fastapi>=0.103.1, uvicorn>=0.23.2, pydantic>=2.3.0
- asyncpg>=0.29.0, redis>=5.0.0, openai, httpx>=0.25.0
- gunicorn (for production)

```dockerfile
# Dockerfile (currently empty)
FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python deps
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Expose port
EXPOSE 8000

# Use gunicorn for production
CMD ["gunicorn", "main:app", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8000"]
```

```yaml
# docker-compose.yml (currently empty)
version: '3.8'
services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - REDIS_URL=redis://redis:6379/0
      - DB_HOST=postgres
    depends_on:
      - postgres
      - redis
    volumes:
      - ./.env:/app/.env

  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: astro_ratan
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: password
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

volumes:
  postgres_data:
```

## 3. Risk Assessment by Change

### 🔴 Authentication Integration - BREAKING CHANGE
**Risk Level**: HIGH
**Impact**: All existing WebSocket clients will break without token support

**Specific Risks**:
- **OTPLess Compatibility**: Current auth.py:72 uses direct API calls - need to extend with JWT issuance
- **Token Validation**: websockets.py:8 currently accepts any connection - adding auth will reject all current clients
- **Migration Path**: No graceful degradation possible - hard cutover required

**Mitigation**:
```python
# Staged rollout approach
@router.websocket("/ws/assistant/{user_id}")
async def assistant_websocket(websocket: WebSocket, user_id: str, token: Optional[str] = Query(None)):
    if settings.REQUIRE_WS_AUTH:  # Feature flag
        if not token:
            await websocket.close(code=4001, reason="Token required")
            return
        await validate_websocket_auth(token, user_id)
    # Continue with existing flow
```

**Test Cases Required**:
1. Valid JWT token → successful connection
2. Invalid JWT token → connection rejected with code 4001
3. Missing token with REQUIRE_WS_AUTH=False → connection accepted (backward compatibility)
4. OTPLess verify → JWT issuance → WebSocket connection flow

### 🔴 Singleton Elimination - DATA MIGRATION RISK
**Risk Level**: HIGH
**Impact**: In-memory WebSocket connections will be lost during deployment

**Specific Risks**:
- **Connection Loss**: connection_manager.py:18 `self.active_connections[user_id] = websocket` stored in memory - Redis migration will drop all active connections
- **Session State**: message_handler.py singleton holds user conversation context - migration may lose session data
- **Redis Dependency**: New dependency on Redis for connection metadata - Redis failure breaks WebSocket functionality

**Migration Strategy**:
```python
# Pre-migration: Backup active connections
async def backup_active_connections():
    """Store current connection count for validation"""
    active_count = len(connection_manager.active_connections)
    await redis_client.set("migration:active_connections_count", active_count)

# Post-migration: Validate Redis schema
async def validate_redis_migration():
    """Ensure Redis connection storage works"""
    test_data = {"user_123": {"connection_id": "test", "connected_at": time.time()}}
    await redis_client.hset("ws_connections", "user_123", json.dumps(test_data))
    retrieved = await redis_client.hget("ws_connections", "user_123")
    assert json.loads(retrieved) == test_data
```

**Test Cases Required**:
1. 10 concurrent WebSocket connections → Redis storage → retrieval validation
2. Redis failure → graceful degradation to in-memory (backward compatibility)
3. Connection cleanup → Redis TTL expiration → memory cleanup

### 🟡 Input Validation - MESSAGE REJECTION RISK
**Risk Level**: MEDIUM
**Impact**: Existing message formats may be rejected by new validation

**Specific Risks**:
- **Fallback Logic**: message_handler.py:31-34 has fallback from "question" to "message" - Pydantic validation must preserve this
- **Message Format**: conversation.py:76-83 WebSocketMessage has `type` and `data` fields - but websockets.py:15 expects direct message format
- **Backward Compatibility**: Existing clients sending different field names may break

**Validation Preservation**:
```python
# Ensure validation allows both question and message fields (as per message_handler.py:31-34)
class WebSocketInputMessage(BaseModel):
    question: Optional[str] = None
    message: Optional[str] = None  # Fallback field preserved
    thread_id: Optional[str] = None
    conversation_id: Optional[str] = None
    
    @root_validator
    def require_question_or_message(cls, values):
        if not values.get('question') and not values.get('message'):
            raise ValueError('Either question or message field required')
        return values
```

**Test Cases Required**:
1. `{"question": "What is my career?"}` → validation passes
2. `{"message": "Tell me about love"}` → validation passes (fallback)
3. `{"question": "", "message": ""}` → validation fails gracefully
4. `{"invalid_field": "data"}` → validation fails with clear error

### 🟡 Docker Infrastructure - ENVIRONMENT MISMATCH RISK
**Risk Level**: MEDIUM  
**Impact**: Environment variable misalignment between local .env and GCP Secret Manager

**Specific Risks**:
- **Hardcoded Values**: client.py:29-32 has hardcoded DB credentials instead of env vars - Docker will use different values
- **GCP Secrets**: config.py:52-54 expects OTPLess credentials from env - Docker must align with GCP Secret Manager
- **Port Conflicts**: docker-compose.yml exposes 5432, 6379 - may conflict with local services

**Environment Alignment**:
```bash
# .env file for Docker (must match GCP Secret Manager)
CLIENT_ID_OTP=${GCP_SECRET_CLIENT_ID_OTP}
CLIENT_SECRET_OTP=${GCP_SECRET_CLIENT_SECRET_OTP}
APP_ID_OTP=${GCP_SECRET_APP_ID_OTP}

# Database - remove hardcoded values from client.py:29-32
DB_HOST=postgres
DB_PORT=5432
DB_NAME=astro_ratan
DB_USER=postgres
DB_PASSWORD=password

# Redis
REDIS_URL=redis://redis:6379/0

# OpenAI
OPENAI_API_KEY=${GCP_SECRET_OPENAI_API_KEY}
OPENAI_MODEL=gpt-4o-mini
MAX_CHART_TOKENS=500
```

**Test Cases Required**:
1. Docker build → successful image creation
2. docker-compose up → all services start without port conflicts
3. Environment variable injection → app configuration validation
4. GCP Secret Manager → local .env alignment verification

## 4. Change Implementation Sequence

### Week 1 Preparation Phase

**Day 1-2: Local Environment Setup**
```bash
# Hardware: 4 vCPU/8GB RAM (per requirements)
# Install Python 3.12, Docker Desktop
pip install -r requirements.txt

# Create .env with GCP secrets
gcloud auth login
gcloud secrets versions access latest --secret="CLIENT_ID_OTP" > .env

# Setup local PostgreSQL and Redis
docker run -d -p 5432:5432 -e POSTGRES_DB=astro_ratan postgres:15
docker run -d -p 6379:6379 redis:7-alpine
```

**Day 3-4: Mock Services**
```python
# Mock Astro Engine (Flask endpoint returning ~2.3MB sample JSON)
@app.route('/generate_chart', methods=['POST'])
def mock_astro_engine():
    return jsonify({"chart_data": "sample_data" * 100000})  # ~2.3MB response

# Mock OpenAI (500-token responses)
@app.route('/chat/completions', methods=['POST'])
def mock_openai():
    return jsonify({
        "choices": [{"message": {"content": "Sample astrological response" * 20}}]
    })
```

**Day 5-6: Test Case Development**
```python
# Manual WebSocket tests
async def test_websocket_connection():
    uri = "ws://localhost:8000/api/ws/assistant/test-user-123"
    async with websockets.connect(uri) as websocket:
        await websocket.send(json.dumps({"question": "Career outlook?"}))
        response = await websocket.recv()
        assert "reply" in json.loads(response)

# Artillery load test preparation (for Week 2)
# load-test.yml
config:
  target: 'ws://localhost:8000'
  phases:
    - duration: 60
      arrivalRate: 10  # 100 users in Week 1, scale to 10k in Week 2
scenarios:
  - name: "WebSocket conversation"
    weight: 100
    engine: ws
```

**Day 7: Change Plan Finalization**
- Backup current repository state
- Document rollback procedures
- Prepare monitoring/logging enhancements
- Validate test environment readiness

### Week 2 Implementation Phase (Next Steps)
1. **Auth Integration**: JWT middleware + OTPLess extension
2. **Validation**: Pydantic models with fallback preservation  
3. **Singletons**: Redis-backed connection management
4. **Docker**: Production-ready containerization

## 5. Test Requirements Summary

### Manual Test Cases (Week 1)
- [ ] 10-100 WebSocket connections with mock JWT tokens
- [ ] Valid message formats: `{"question": "..."}`, `{"message": "..."}`
- [ ] Invalid tokens rejected with code 4001
- [ ] Transit chart computation (1 per session)
- [ ] Mock service integration (Astro Engine, OpenAI)

### Artillery Load Test Outline (Week 2)
```yaml
# Ramp from 100 users (Week 1) to 10k users (Week 2)
# Target: <100ms latency, <1% error rate
# 1 message per session (transit trigger pattern)
```

### Regression Testing
- [ ] Existing message fallback logic preserved
- [ ] Chart interpretation flow unchanged
- [ ] Database connection pool functionality
- [ ] Redis cache TTL behavior (1 hour for transit)

## 6. Risk Mitigation Strategies

1. **Feature Flags**: Enable gradual rollout of auth requirements
2. **Backup Procedures**: Snapshot repository before each change
3. **Circuit Breakers**: Graceful degradation for Redis/external service failures
4. **Monitoring**: Enhanced DEBUG logging for change impact tracking
5. **Rollback Plans**: Documented reversion steps for each modification

## 7. Success Criteria

- [ ] Dependency map 100% validated against actual code
- [ ] Local development environment functional
- [ ] Test cases covering all breaking change scenarios
- [ ] Docker infrastructure ready for Week 2 implementation
- [ ] Risk mitigation strategies documented and tested

---

**Status**: Week 1 analysis complete. Ready for implementation phase with validated dependency map, confirmed modification points, and comprehensive risk assessment.
