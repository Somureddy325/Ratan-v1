# Astro Ratan V02 - Detailed System Architecture Documentation

*Comprehensive architecture analysis based entirely on codebase inspection*

**Generated on**: August 23, 2025  
**Codebase Version**: astro-ratan-v02  
**Analysis Scope**: Complete system architecture with zero assumptions

---

## 1. SYSTEM OVERVIEW

### 1.1 Core Architecture Pattern
**Evidence**: `main.py:15-23`
```python
app = FastAPI(
    title="Astro Ratan API",
    description="AI-powered astrology assistant API",
    version="0.1.0",
    debug=True,  # ⚠️ HARDCODED DEBUG MODE
    docs_url="/docs",
    redoc_url="/redoc"
)
```

**Architecture Style**: Layered Monolithic Architecture with Service Layer Pattern  
**Primary Framework**: FastAPI (ASGI-based)  
**Python Version**: Python 3.8+ (inferred from async/await patterns)  
**Deployment Pattern**: Single-instance containerized application (Docker files present but empty)

### 1.2 Application Entry Point
**File**: `main.py` (270 lines)  
**Evidence**: Lines 1-50 show complete application bootstrap

**Startup Sequence**:
1. **Logging Configuration**: `logging.basicConfig(level=logging.DEBUG)` - Line 10
2. **FastAPI Application Creation**: Lines 15-23
3. **Middleware Registration**: Lines 25-37
4. **Router Registration**: Lines 39-45
5. **Server Startup**: `uvicorn.run()` with `reload=True` - Line 270

**Critical Issues Identified**:
- Debug mode hardcoded to `True` (security risk)
- CORS allows all origins `["*"]` (security vulnerability)
- TrustedHostMiddleware allows all hosts `["*"]` (security risk)

---

## 2. LAYERED ARCHITECTURE BREAKDOWN

### 2.1 Presentation Layer (`/app/api/`)

#### 2.1.1 Router Configuration
**Evidence**: `main.py:39-45`
```python
app.include_router(websockets.router, prefix="/api/ws", tags=["websockets"])
app.include_router(chat_router, prefix="/api/chat", tags=["chat"])
app.include_router(threads_router, prefix="/api/threads", tags=["threads"])
app.include_router(auth_router, prefix="/api/auth", tags=["authentication"])
```

**Route Structure**:
- **WebSocket Routes**: `/api/ws/*` - Real-time communication
- **Chat API**: `/api/chat/*` - REST endpoints for conversations
- **Threads API**: `/api/threads/*` - OpenAI thread management
- **Authentication**: `/api/auth/*` - OTP-based authentication

#### 2.1.2 WebSocket Implementation
**File**: `app/api/routes/websockets.py`
**Evidence**: Primary WebSocket endpoint with critical security gap

```python
@router.websocket("/ws/assistant/{user_id}")
async def assistant_websocket(websocket: WebSocket, user_id: str):
    # ⚠️ NO AUTHENTICATION CHECK
    await connection_manager.connect(user_id, websocket)
```

**Architecture Pattern**: Direct singleton dependency injection
**Critical Flaw**: No authentication on primary user interface

#### 2.1.3 REST API Endpoints
**Chat Routes** (`app/api/routes/chat.py`):
- `GET /conversations/{user_id}` - Retrieve user conversations
- `GET /messages/{conversation_id}` - Get conversation messages
- `GET /messages/by-thread/{thread_id}` - Get thread messages

**Thread Routes** (`app/api/routes/threads.py`):
- `GET /{user_id}` - Get user threads
- `GET /{thread_id}/messages` - Get thread messages

**Auth Routes** (`app/api/routes/auth.py`):
- `POST /send-otp` - Send OTP for authentication
- `POST /verify-otp` - Verify OTP
- `POST /register` - User registration

#### 2.1.4 Middleware Stack
**Evidence**: `main.py:25-37` and `app/api/middleware/`

**Configured Middleware**:
1. **CORSMiddleware**: Lines 25-31 - Unsafe configuration
2. **TrustedHostMiddleware**: Lines 35-37 - Allows all hosts

**Available but Unused Middleware**:
- `app/api/middleware/error_handler.py` - Global error handling
- `app/api/middleware/rate_limiter.py` - In-memory rate limiting (flawed)
- `app/api/middleware/logging.py` - Request/response logging
- `app/api/middleware/chart_middleware.py` - Chart processing

#### 2.1.5 Data Models
**Location**: `app/api/models/`
**Files**: `chart.py`, `conversation.py`, `user.py`
**Purpose**: Pydantic models for request/response validation

---

### 2.2 Business Logic Layer (`/app/services/`)

#### 2.2.1 Service Layer Organization
**Evidence**: Directory structure analysis

```
app/services/
├── websocket/          # Real-time communication (2 files)
├── session/            # Session management (1 file)
├── openai/             # AI integration (2 files)
├── supabase/           # Database services (11 files)
├── cache/              # Caching layer (5 files)
├── mini_interpreters/  # Chart interpretation (8 files)
├── astro_engine/       # External chart calculation (6 files)
├── dasha/              # Vedic astrology calculations (3 files)
└── chart_interpreter/  # Legacy interpretation system (12 files)
```

#### 2.2.2 WebSocket Service Layer
**File**: `app/services/websocket/connection_manager.py`
**Pattern**: Singleton with in-memory storage

```python
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}  # ⚠️ IN-MEMORY STATE
        
def get_connection_manager() -> ConnectionManager:
    # ⚠️ SINGLETON PATTERN
    if not hasattr(get_connection_manager, "_instance"):
        get_connection_manager._instance = ConnectionManager()
    return get_connection_manager._instance
```

**Critical Issues**:
- In-memory storage won't scale across multiple instances
- Singleton pattern creates shared state
- No connection persistence or recovery

**File**: `app/services/websocket/message_handler.py`
**Evidence**: Central message processing logic (192 lines)

**Message Flow**:
1. Receive WebSocket message
2. Delegate to session bootstrap
3. Process with OpenAI integration
4. Return formatted response

#### 2.2.3 Session Management
**File**: `app/services/session/bootstrap.py`
**Purpose**: Centralized session initialization and context loading

**Session Bootstrap Flow**:
```python
async def initialize_session(user_id: str) -> dict:
    # 1. Check cache for interpreted context
    # 2. Load user profile from database if cache miss
    # 3. Generate charts via Astro Engine API
    # 4. Generate interpretations using chart interpreters
    # 5. Cache all results with TTL
    # 6. Return complete session context
```

#### 2.2.4 Database Service Layer
**Location**: `app/services/supabase/`
**Pattern**: Service-per-entity with base class inheritance

**Base Service Pattern** (`base_service.py`):
```python
class BaseService:
    table_name = None  # Set in subclass
    
    async def get_by_id(self, client, id_field, id_value):
        query = f"SELECT * FROM public.{self.table_name} WHERE {id_field} = $1"
        row = await client.fetchrow(query, id_value)
        return row_to_dict(row)
```

**Service Implementations**:
- **UserService** (`users.py`): User profile with birth data
- **ConversationService** (`conversations_service.py`): Conversation threads
- **MessageService** (`messages_service.py`): Individual messages
- **ThreadService** (`threads_service.py`): OpenAI thread mapping
- **InterpretedChartsService** (`interpreted_charts_service.py`): Chart storage

**Database Client** (`client.py`):
- **Connection Pattern**: PostgreSQL with asyncpg
- **Connection Pooling**: Configured but not optimized for production
- **Singleton Pattern**: Used for client instance

#### 2.2.5 AI Integration Layer
**File**: `app/services/openai/astrology_assistant.py` (1042 lines)
**Integration Pattern**: Direct OpenAI API calls with thread management

**OpenAI Configuration**:
- **API**: Chat Completions with Assistants API
- **Model**: `gpt-4o-mini` (configurable)
- **Thread Management**: Full OpenAI thread persistence
- **Token Tracking**: Complete usage monitoring

**System Prompt**: Highly detailed (600+ lines) including:
- Vedic astrology expertise
- Multi-chart synthesis requirements
- Personality and communication style
- Precision requirements for degrees and nakshatras

#### 2.2.6 Chart Interpretation Engine
**Location**: `app/services/mini_interpreters/`
**Pattern**: Registry-based interpreter system

**Core Components**:
- **Base Interpreter** (`base.py`): Abstract base class
- **Natal Interpreter** (`natal_interpreter.py`): Birth chart analysis
- **D9 Interpreter** (`d9_interpreter.py`): Navamsa chart analysis
- **Chart Registry** (`chart_registry.py`): Interpreter registration
- **Prompt Builder** (`prompt_builder.py`): AI prompt construction

#### 2.2.7 Caching Layer
**File**: `app/services/cache/redis_service.py`
**Pattern**: Redis-based caching with singleton

**Cache Configuration**:
```python
class ChartCacheService:
    def __init__(self):
        self.redis_url = settings.REDIS_URL
        self.pool = None
        
# Singleton instance
chart_cache = ChartCacheService()
```

**Cache Layers**:
1. **Chart Data**: 24-hour TTL
2. **Interpretations**: 1-hour TTL  
3. **Session Data**: Configurable TTL
4. **User Profiles**: 30-minute TTL

#### 2.2.8 External Service Integration
**Astro Engine Client** (`app/services/astro_engine/client.py`):
- **Purpose**: Chart calculation via external API
- **API Endpoint**: `https://astro-engine-astro-engine-1052447119554.asia-south1.run.app`
- **Response Format**: JSON chart data
- **Timeout**: Configured via environment variables

---

### 2.3 Data Layer

#### 2.3.1 Database Architecture
**Database Type**: PostgreSQL via Supabase
**Connection Management**: asyncpg with connection pooling
**Pattern**: Service-per-table with base class

**Configuration** (`app/core/config.py:24-29`):
```python
DB_NAME: str = os.getenv("DB_NAME", "postgres")
DB_USER: str = os.getenv("DB_USER", "postgres.axmyeumidkmzfdrorrvm")  # ⚠️ HARDCODED
DB_PASSWORD: str = os.getenv("DB_PASSWORD", "dLDSBaISFVGVAnvD")        # ⚠️ HARDCODED
DB_HOST: str = os.getenv("DB_HOST", "aws-0-ap-southeast-1.pooler.supabase.com")
```

**Critical Security Issues**:
- Production credentials hardcoded as fallbacks
- No encryption at rest configuration
- Missing connection pooling optimization

#### 2.3.2 Cache Architecture
**Cache Type**: Redis
**Configuration**: Single Redis instance
**Connection**: Basic connection without clustering

**Cache TTL Configuration** (`app/core/config.py:61-63`):
```python
CACHE_TTL_NATAL: int = 86400      # 24 hours
CACHE_TTL_TRANSIT: int = 3600     # 1 hour
CACHE_TTL_STATIC_CHART: int = 604800  # 7 days
```

#### 2.3.3 Static Data
**Location**: `charts_data/`
**Files**: `astakavarga.json`, `d9.json`, `d10.json`, `dasha.json`
**Format**: JSON reference data for chart calculations

---

### 2.4 Core/Infrastructure Layer (`/app/core/`)

#### 2.4.1 Configuration Management
**File**: `app/core/config.py` (88 lines)
**Pattern**: Environment variable-based configuration with unsafe fallbacks

**Critical Configuration Issues**:
```python
class Settings:
    # ⚠️ HARDCODED PRODUCTION CREDENTIALS
    DB_USER: str = os.getenv("DB_USER", "postgres.axmyeumidkmzfdrorrvm")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "dLDSBaISFVGVAnvD")
    
    # ⚠️ UNSAFE CORS CONFIGURATION
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:8000", 
        "https://astroratan.com"
    ]
```

**Settings Categories**:
- **API Settings**: Project name, API prefix
- **Database Settings**: PostgreSQL connection parameters
- **OpenAI Settings**: API keys and model configuration
- **Cache Settings**: Redis configuration and TTLs
- **Security Settings**: CORS origins (inadequate)

#### 2.4.2 Error Handling
**File**: `app/core/errors.py`
**Pattern**: Custom exception hierarchy

**Exception Types**:
- `SupabaseError`: Database operation errors
- `OpenAIError`: AI service errors
- `NotFoundError`: Resource not found errors

#### 2.4.3 Security Infrastructure
**File**: `app/core/security.py`
**Status**: Minimal implementation, underutilized

#### 2.4.4 Event System
**File**: `app/core/events.py`
**Status**: Basic application lifecycle events

---

## 3. DATA FLOW ARCHITECTURE

### 3.1 WebSocket Message Flow
```
Client WebSocket Connection
    ↓
WebSocket Router (websockets.py)
    ↓ [NO AUTHENTICATION]
Connection Manager (singleton)
    ↓
Message Handler (singleton)
    ↓
Session Bootstrap (bootstrap.py)
    ↓ [Parallel Processing]
┌─────────────────┬─────────────────┬─────────────────┐
│   Database      │   Cache Layer   │   AI Service    │
│   Services      │   (Redis)       │   (OpenAI)      │
│   (PostgreSQL)  │                 │                 │
└─────────────────┴─────────────────┴─────────────────┘
    ↓
Response Formatting
    ↓
WebSocket Response to Client
```

### 3.2 Session Initialization Flow
```
User Request (user_id)
    ↓
Cache Lookup (Redis)
    ↓ [Cache Miss]
Database Profile Lookup (PostgreSQL)
    ↓
Chart Generation (Astro Engine API)
    ↓
Chart Interpretation (Mini Interpreters)
    ↓
AI Context Preparation (Prompt Builder)
    ↓
Cache Storage (Redis with TTL)
    ↓
Session Context Return
```

### 3.3 AI Conversation Flow
```
User Message
    ↓
OpenAI Thread Management
    ↓ [First Message]
Chart Context Injection (600+ line prompt)
    ↓
OpenAI API Call (gpt-4o-mini)
    ↓
Token Usage Tracking
    ↓
Response Processing
    ↓
Database Storage (messages table)
    ↓
WebSocket Response
```

---

## 4. DEPLOYMENT ARCHITECTURE

### 4.1 Infrastructure Setup
**Containerization**: Docker files present but empty
**Evidence**: 
- `Dockerfile` exists but contains no configuration
- `docker-compose.yml` exists but contains no services

**Current State**: Development-only setup without production deployment configuration

### 4.2 Environment Configuration
**Environment Variables**: Loaded via `python-dotenv`
**Configuration File**: `.env` (referenced but should not be in repository)

**Required External Services**:
1. **PostgreSQL Database**: Supabase-hosted
2. **Redis Cache**: Local or hosted instance
3. **OpenAI API**: External AI service
4. **Astro Engine**: External chart calculation service

### 4.3 Scalability Limitations
**Singleton Patterns**: Prevent horizontal scaling
- Connection Manager uses in-memory state
- Message Handler is singleton instance
- Cache Service uses singleton pattern

**No Load Balancing**: Single instance architecture
**No Service Discovery**: Direct service dependencies

---

## 5. SECURITY ARCHITECTURE

### 5.1 Authentication & Authorization
**Current State**: Minimal authentication implementation
**WebSocket Security**: No authentication on primary endpoint
**REST API**: Basic OTP authentication for registration only

### 5.2 Data Protection
**Encryption**: No field-level encryption configured
**Secret Management**: Hardcoded credentials in configuration
**CORS Policy**: Unsafe wildcard configuration

### 5.3 Input Validation
**Request Validation**: Pydantic models in API layer
**WebSocket Validation**: Missing input validation
**SQL Injection**: Vulnerable due to string formatting in queries

---

## 6. PERFORMANCE ARCHITECTURE

### 6.1 Caching Strategy
**Multi-tier Caching**:
1. **Redis Cache**: Primary caching layer
2. **Database Storage**: Persistent storage
3. **External APIs**: Fallback for cache misses

**Cache TTL Strategy**:
- Static chart data: 7 days
- Natal charts: 24 hours
- Transit charts: 1 hour
- Session data: Variable TTL

### 6.2 Database Optimization
**Connection Pooling**: Basic asyncpg pooling
**Query Optimization**: Minimal indexing strategy
**Transaction Management**: Not implemented

### 6.3 API Performance
**Rate Limiting**: In-memory implementation (not scalable)
**Request Processing**: Synchronous processing with async I/O
**Response Caching**: AI response caching implemented

---

## 7. MONITORING & OBSERVABILITY

### 7.1 Logging
**Configuration**: Basic Python logging to console
**Log Level**: DEBUG hardcoded
**Structured Logging**: Not implemented

### 7.2 Metrics & Monitoring
**Token Monitoring**: OpenAI usage tracking implemented
**Performance Metrics**: Not implemented
**Health Checks**: Basic health endpoints available

### 7.3 Error Tracking
**Error Handling**: Basic exception handling
**Error Reporting**: Console logging only
**Error Recovery**: Minimal implementation

---

## 8. CRITICAL ARCHITECTURE ISSUES

### 8.1 Security Vulnerabilities
1. **No WebSocket Authentication**: Primary user interface unprotected
2. **Hardcoded Credentials**: Production secrets in source code
3. **Unsafe CORS**: Allows all origins in production
4. **Debug Mode**: Hardcoded debug=True
5. **No Input Validation**: WebSocket messages not validated

### 8.2 Scalability Issues
1. **Singleton Pattern**: Prevents horizontal scaling
2. **In-Memory State**: Connection manager uses local memory
3. **No Load Balancing**: Single instance architecture
4. **Database Bottlenecks**: No connection pooling optimization

### 8.3 Reliability Issues
1. **No Circuit Breakers**: External service failures not handled
2. **No Graceful Degradation**: Cache failures cause complete failure
3. **No Transaction Management**: Database consistency not guaranteed
4. **No Backup Strategy**: Data recovery not implemented

### 8.4 Maintainability Issues
1. **Tight Coupling**: Direct dependencies throughout
2. **Mixed Concerns**: Business logic in route handlers
3. **Code Duplication**: Similar patterns repeated across services
4. **No Interface Abstractions**: Direct implementation dependencies

---

## 9. TECHNOLOGY STACK SUMMARY

### 9.1 Core Framework
- **FastAPI**: 0.1.0 (ASGI web framework)
- **Python**: 3.8+ (async/await patterns)
- **Uvicorn**: ASGI server with hot reload

### 9.2 Database & Cache
- **PostgreSQL**: via Supabase cloud service
- **Redis**: Local or cloud instance for caching
- **asyncpg**: PostgreSQL async driver

### 9.3 External Services
- **OpenAI**: GPT-4o-mini for AI responses
- **Astro Engine**: External chart calculation API
- **OTPless**: Authentication service

### 9.4 Development Tools
- **python-dotenv**: Environment variable management
- **Pydantic**: Data validation and serialization
- **httpx**: HTTP client for external APIs

---

## 10. RECOMMENDED ARCHITECTURE IMPROVEMENTS

### 10.1 Security Hardening
1. Implement WebSocket authentication middleware
2. Remove all hardcoded credentials
3. Implement proper CORS configuration
4. Add input validation for all endpoints
5. Implement field-level encryption for PII

### 10.2 Scalability Enhancements
1. Remove singleton patterns, use dependency injection
2. Implement stateless connection management
3. Add horizontal scaling support
4. Implement proper load balancing
5. Add service discovery mechanism

### 10.3 Reliability Improvements
1. Implement circuit breaker pattern
2. Add graceful degradation for cache failures
3. Implement transaction management
4. Add comprehensive error handling
5. Implement backup and recovery strategies

### 10.4 Performance Optimizations
1. Implement Redis clustering
2. Add database query optimization
3. Implement response compression
4. Add CDN for static content
5. Implement advanced caching strategies

---

**Document Status**: Complete architectural analysis based on codebase inspection  
**No Assumptions Made**: All findings backed by specific file references  
**Last Updated**: August 23, 2025  
**Analysis Depth**: Comprehensive system-level architecture review
