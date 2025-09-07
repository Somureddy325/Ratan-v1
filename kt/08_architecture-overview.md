# System Architecture Overview

## Architectural Philosophy

The Astro Ratan system implements a modern, scalable microservices-inspired architecture within a FastAPI monolith. The design emphasizes domain separation, service isolation, and horizontal scalability while maintaining development simplicity and operational efficiency.

## High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER                            │
├─────────────────────────────────────────────────────────────────┤
│  Web Clients    │  Mobile Apps   │  WebSocket Clients           │
│  (React/Vue)    │  (React Native)│  (Real-time Chat)           │
└─────────────────┬───────────────┬─────────────────────────────────┘
                  │               │
┌─────────────────┴───────────────┴─────────────────────────────────┐
│                     API GATEWAY / LOAD BALANCER                  │
│                    (NGINX / CloudFlare)                          │
└─────────────────┬───────────────┬─────────────────────────────────┘
                  │               │
┌─────────────────┴───────────────┴─────────────────────────────────┐
│                    FASTAPI APPLICATION                           │
├─────────────────────────────────────────────────────────────────┤
│                     PRESENTATION LAYER                           │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ │
│  │   REST API  │ │  WebSocket  │ │ Middleware  │ │ Auth Layer  │ │
│  │  Endpoints  │ │  Handlers   │ │ (CORS/Rate) │ │   (JWT)     │ │
│  └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘ │
├─────────────────────────────────────────────────────────────────┤
│                    BUSINESS LOGIC LAYER                          │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ │
│  │   Chart     │ │  AI/OpenAI  │ │  WebSocket  │ │  Session    │ │
│  │ Orchestrator│ │  Assistant  │ │  Manager    │ │  Bootstrap  │ │
│  └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘ │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ │
│  │    Mini     │ │   Cache     │ │   Queue     │ │  Database   │ │
│  │Interpreters │ │  Services   │ │  Manager    │ │  Services   │ │
│  └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘ │
├─────────────────────────────────────────────────────────────────┤
│                      DATA ACCESS LAYER                           │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ │
│  │  Supabase   │ │    Redis    │ │   External  │ │   Local     │ │
│  │   Client    │ │   Client    │ │   API       │ │   Storage   │ │
│  │             │ │             │ │   Clients   │ │             │ │
│  └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘ │
└─────────────────┬───────────────┬─────────────────────────────────┘
                  │               │
┌─────────────────┴───────────────┴─────────────────────────────────┐
│                    EXTERNAL SERVICES                             │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ │
│  │  Supabase   │ │ Redis Cloud │ │   OpenAI    │ │ Astro Engine│ │
│  │ PostgreSQL  │ │   / Local   │ │  Assistant  │ │  (Charts)   │ │
│  └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘ │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ │
│  │   OTPless   │ │   Logging   │ │ Monitoring  │ │  Analytics  │ │
│  │ (Auth SMS)  │ │  Services   │ │   Tools     │ │   Tools     │ │
│  └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

## Core Architectural Patterns

### 1. Layered Architecture

#### Presentation Layer (`app/api/`)
**Responsibility**: External interface and request/response handling
- **REST API Endpoints**: Standard HTTP API with OpenAPI documentation
- **WebSocket Handlers**: Real-time communication for chat interface
- **Middleware Stack**: CORS, rate limiting, authentication, error handling
- **Data Validation**: Pydantic models for type safety and validation

#### Business Logic Layer (`app/services/`)
**Responsibility**: Domain logic and orchestration
- **Service Layer**: Domain-specific business logic encapsulation
- **Orchestration Services**: Coordination between multiple domain services
- **AI Integration**: OpenAI assistant integration with conversation management
- **Chart Processing**: Astrological chart generation and interpretation pipeline

#### Data Access Layer (`app/services/supabase/`, `app/services/cache/`)
**Responsibility**: Data persistence and external service integration
- **Database Services**: Supabase/PostgreSQL integration with connection pooling
- **Caching Layer**: Redis-based multi-level caching strategy
- **External APIs**: Astro Engine, OpenAI, OTPless integration
- **Queue Management**: Background task processing

### 2. Domain-Driven Design (DDD) Principles

#### Bounded Contexts
```
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│   User Domain   │  │  Chart Domain   │  │   AI Domain     │
│                 │  │                 │  │                 │
│ • Authentication│  │ • Generation    │  │ • Conversations │
│ • Profile Mgmt  │  │ • Interpretation│  │ • Assistants    │
│ • Preferences   │  │ • Caching       │  │ • Context Mgmt  │
└─────────────────┘  └─────────────────┘  └─────────────────┘
```

#### Entity Relationships
```
User ──────→ Charts ──────→ Interpretations
  │             │              │
  └─→ Sessions ─┘              │
  │                           │
  └─→ Conversations ──────────┘
```

### 3. Service Architecture Patterns

#### Singleton Pattern
```python
# AstroEngineClient: Single instance for external API calls
class AstroEngineClient:
    _instance = None
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
```

#### Factory Pattern
```python
# Chart Interpreter Factory: Dynamic interpreter selection
def create_interpreter(chart_type: str) -> BaseMiniInterpreter:
    interpreters = {
        "natal": NatalMiniInterpreter,
        "d9": D9Interpreter,
        "transit": TransitInterpreter
    }
    return interpreters[chart_type]()
```

#### Repository Pattern
```python
# Database Access Abstraction
class BaseService:
    async def get(self, id: str): pass
    async def create(self, data: dict): pass
    async def update(self, id: str, data: dict): pass
    async def delete(self, id: str): pass
```

## Data Flow Architecture

### 1. Real-time Communication Flow

```
Client WebSocket ──→ API Layer ──→ WebSocket Manager ──→ Redis
                                        │
                                        ▼
                     Session Bootstrap ←─ Connection Manager
                                        │
                                        ▼
                     Chart Services ←─── Message Handler
                                        │
                                        ▼
                     AI Assistant ←──── Business Logic
                                        │
                                        ▼
Client WebSocket ←── API Layer ←───── Response Format
```

### 2. Chart Generation Pipeline

```
User Request ──→ API Validation ──→ Chart Orchestrator
                                           │
                                           ▼
Cache Check ────→ Redis ────→ [Hit] ──→ Return Cached
     │                              
     ▼ [Miss]                       
Astro Engine ──→ Generate Chart ──→ Store in DB & Cache
     │                              
     ▼                              
AI Interpreter ──→ Generate Analysis ──→ Store Interpretation
     │                              
     ▼                              
Format Response ──→ Return to Client
```

### 3. Authentication Flow

```
Client ──→ OTP Request ──→ OTPless Service ──→ SMS/WhatsApp
   │                                             │
   ▼                                             ▼
OTP Input ──→ Verify OTP ──→ OTPless Service ──→ Validation
   │                                             │
   ▼                                             ▼
JWT Generation ──→ Token Store ──→ Redis Cache ──→ Session
   │                                             │
   ▼                                             ▼
WebSocket Auth ──→ Token Validation ──→ User Context
```

## Scalability Architecture

### 1. Horizontal Scaling Strategy

#### Load Balancing
```
┌─────────────┐
│   NGINX     │ ──→ App Instance 1 (Port 8001)
│ Load        │ ──→ App Instance 2 (Port 8002)
│ Balancer    │ ──→ App Instance 3 (Port 8003)
└─────────────┘ ──→ App Instance N (Port 800N)
```

#### Redis-based Session Sharing
```python
# WebSocket connections stored in Redis for cross-instance access
class ConnectionManager:
    async def store_connection(self, user_id: str, connection_id: str):
        await redis.setex(
            f"ws_connection:{user_id}:{connection_id}",
            settings.WS_CONNECTION_TTL,
            connection_data
        )
```

#### Database Connection Pooling
```python
# Optimized for high-concurrency deployment
class SupabaseClient:
    def __init__(self):
        self.pool_size = settings.DB_MAX_CONNECTIONS  # 50 for production
        self.connection_timeout = settings.DB_TIMEOUT  # 30 seconds
```

### 2. Caching Strategy

#### Multi-Level Caching
```
Application ──→ L1: In-Memory ──→ L2: Redis ──→ L3: Database
                    (seconds)       (minutes)     (persistent)
```

#### Cache TTL Strategy
```python
CACHE_TTL_SETTINGS = {
    "user_profile": 3600,        # 1 hour
    "natal_chart": 86400,        # 24 hours (stable data)
    "transit_chart": 1800,       # 30 minutes (dynamic data)
    "interpretation": 604800,     # 7 days (AI-generated content)
    "session_data": 7200         # 2 hours
}
```

### 3. Performance Optimization

#### Async Processing
```python
# Non-blocking operations throughout the stack
async def handle_chart_request(user_id: str):
    # Parallel execution of independent operations
    user_task = asyncio.create_task(get_user(user_id))
    cache_task = asyncio.create_task(check_cache(user_id))
    
    user, cached_chart = await asyncio.gather(user_task, cache_task)
```

#### Background Processing
```python
# Redis-based queue for heavy operations
async def queue_chart_generation(user_id: str, chart_type: str):
    await redis_queue.enqueue({
        "task": "generate_chart",
        "user_id": user_id,
        "chart_type": chart_type,
        "priority": "normal"
    })
```

## Security Architecture

### 1. Authentication & Authorization

#### JWT-based Security
```
Client ──→ OTP Verification ──→ JWT Token ──→ API Access
                                     │
                                     ▼
                              WebSocket Auth ──→ Real-time Access
```

#### Role-Based Access Control
```python
class UserRole(Enum):
    FREE_USER = "free"
    PREMIUM_USER = "premium" 
    ADMIN = "admin"

# JWT Claims include role for authorization
jwt_payload = {
    "user_id": user_id,
    "role": user.role,
    "subscription_type": user.subscription_type
}
```

### 2. Input Validation & Sanitization

#### Pydantic Validation
```python
class ChartRequest(BaseModel):
    birth_date: date
    birth_time: time
    latitude: confloat(ge=-90, le=90)
    longitude: confloat(ge=-180, le=180)
    timezone_offset: confloat(ge=-12, le=14)
```

#### WebSocket Message Validation
```python
class WebSocketMessage(BaseModel):
    question: constr(max_length=2000)  # DoS protection
    message_type: Literal["question", "context"]
    metadata: Optional[Dict[str, Any]] = None
```

### 3. Data Protection

#### Environment-based Secrets
```python
# No hardcoded credentials
class Settings:
    JWT_SECRET: str = os.getenv("JWT_SECRET")  # Required
    DB_PASSWORD: str = os.getenv("DB_PASSWORD")  # Required
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY")  # Required
```

#### Connection Security
```python
# TLS/SSL for all external connections
SUPABASE_CLIENT = create_client(
    supabase_url=settings.SUPABASE_URL,
    supabase_key=settings.SUPABASE_KEY,
    options=ClientOptions(
        auto_refresh_token=True,
        persist_session=True,
        storage=MemoryStorage(),
        realtime={"timeout": 10}
    )
)
```

## Integration Architecture

### 1. External Service Integration

#### OpenAI Integration
```
Application ──→ Assistant Provider ──→ OpenAI API
                      │
                      ▼
              Thread Management ──→ Conversation History
                      │
                      ▼
              Token Monitoring ──→ Usage Analytics
```

#### Astro Engine Integration
```
Chart Request ──→ Data Validation ──→ External API Call
                                            │
                                            ▼
Error Handling ←── Response Processing ←── Chart Data
      │
      ▼
Fallback Logic ──→ Cached/Default Charts
```

### 2. Service Communication Patterns

#### Synchronous Communication
```python
# Direct service calls for immediate responses
result = await chart_service.generate_natal_chart(birth_data)
interpretation = await interpreter.analyze(result)
```

#### Asynchronous Communication
```python
# Queue-based for heavy operations
await background_queue.enqueue("generate_all_charts", user_id)
await notification_service.send_completion_notice(user_id)
```

## Deployment Architecture

### 1. Containerization Strategy

#### Docker Multi-stage Build
```dockerfile
# Build stage
FROM python:3.12-slim as builder
COPY requirements.txt .
RUN pip wheel --wheel-dir /wheels -r requirements.txt

# Runtime stage
FROM python:3.12-slim
COPY --from=builder /wheels /wheels
RUN pip install --no-cache /wheels/*
```

#### Docker Compose Orchestration
```yaml
services:
  app:
    build: .
    ports: ["8000:8000"]
    depends_on: [redis]
    environment:
      - REDIS_URL=redis://redis:6379/0
  
  redis:
    image: redis:7-alpine
    volumes: ["redis_data:/data"]
```

### 2. Production Deployment

#### Zero-downtime Deployment
```bash
# Blue-green deployment strategy
docker-compose -f docker-compose.blue.yml up -d
# Health check and traffic switch
docker-compose -f docker-compose.green.yml down
```

#### Environment Configuration
```bash
# Production environment variables
ENVIRONMENT=production
REDIS_CONNECTION_POOL_SIZE=50
DB_MAX_CONNECTIONS=100
WORKERS=8
LOG_LEVEL=WARNING
```

## Monitoring and Observability

### 1. Health Monitoring

#### Health Check Endpoints
```python
@router.get("/health")
async def comprehensive_health_check():
    return {
        "status": "healthy",
        "services": {
            "database": await check_database_health(),
            "redis": await check_redis_health(),
            "openai": await check_openai_health(),
            "astro_engine": await check_astro_engine_health()
        }
    }
```

### 2. Performance Monitoring

#### Application Metrics
```python
# Performance tracking throughout the application
@monitor_performance("chart_generation")
async def generate_chart(birth_data: dict):
    start_time = time.time()
    # Chart generation logic
    duration = time.time() - start_time
    metrics.histogram("chart_generation_duration", duration)
```

### 3. Error Tracking

#### Structured Logging
```python
logger.error(
    "Chart generation failed",
    extra={
        "user_id": user_id,
        "chart_type": chart_type,
        "error_type": type(error).__name__,
        "duration": duration,
        "request_id": request_id
    }
)
```

This architecture overview provides a comprehensive understanding of the Astro Ratan system's design, patterns, and operational characteristics, enabling effective development, deployment, and maintenance of the application.
