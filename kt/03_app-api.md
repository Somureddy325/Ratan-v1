# App API Layer Documentation

## Purpose of the API Layer

The `app/api/` folder represents the presentation layer of the Astro Ratan application, implementing a FastAPI-based REST API with WebSocket support. This layer handles all external communication, request/response processing, authentication, validation, and routing to appropriate business logic services.

## Subfolder/File Breakdown

### `dependencies.py` - Dependency Injection Hub
**Role**: Central dependency management for FastAPI routes with service injection and authentication

**Key Dependencies**:
- **Service Dependencies**: User, chart, conversation, assistant services
- **Cache Dependencies**: Redis-based chart caching service
- **WebSocket Dependencies**: Connection manager and message handler
- **Authentication Dependencies**: JWT token verification, API key validation
- **Monitoring Dependencies**: Token usage monitoring service

**Authentication Functions**:
- **`verify_websocket_auth()`**: Feature flag-aware WebSocket authentication
- **`get_websocket_user()`**: User extraction from JWT tokens
- **`api_key_auth()`**: API key validation for protected endpoints
- **Manual verification utilities**: For custom authentication logic

**Design Pattern**: Uses FastAPI's dependency injection system for clean separation of concerns

### `middleware/` - Request/Response Processing
**Role**: Cross-cutting concerns handled at the middleware layer

#### `__init__.py` - Middleware Module Registry
- Imports and exposes all middleware components
- Centralized middleware management

#### `chart_middleware.py` - Chart Processing Middleware
- **Size**: 16,598 bytes (largest middleware file)
- **Role**: Chart-specific request processing and validation
- **Functions**: Chart data preprocessing, validation, transformation
- **Integration**: Chart generation pipeline integration

#### `error_handler.py` - Global Error Management
- **Role**: Centralized exception handling and error response formatting
- **Features**: HTTP status code mapping, structured error responses
- **Integration**: Converts custom application exceptions to HTTP responses

#### `logging.py` - Request Logging Middleware
- **Role**: HTTP request/response logging for monitoring and debugging
- **Features**: Request tracing, performance monitoring, audit trails

#### `rate_limiter.py` - API Rate Limiting
- **Role**: Request rate limiting and DoS protection
- **Features**: Per-IP rate limiting, configurable thresholds
- **Integration**: Redis-based rate limit storage

### `models/` - Pydantic Data Models
**Role**: Request/response data validation and serialization

#### `__init__.py` - Model Registry
- Centralized model imports and exports
- Type system organization

#### `chart.py` - Chart Data Models
- **Size**: 7,079 bytes (comprehensive chart modeling)
- **Models**: Chart request/response structures, validation rules
- **Features**: Astrological chart data validation, type safety

#### `conversation.py` - Conversation Models
- **Models**: Conversation and message data structures
- **Features**: Chat history validation, message threading

#### `user.py` - User Models
- **Models**: User registration, authentication, profile data
- **Features**: User data validation, phone number normalization

#### `websocket.py` - WebSocket Message Models
- **Size**: 10,774 bytes (extensive WebSocket modeling)
- **Models**: WebSocket message structures, validation
- **Features**: Real-time message validation, error responses
- **Security**: Input validation for RISK-003 mitigation

### `routes/` - API Endpoint Definitions
**Role**: HTTP and WebSocket endpoint implementations

#### `__init__.py` - Routes Module Registry
- Route organization and imports

#### `auth.py` - Authentication Endpoints
- **Size**: Most complex route file with JWT integration
- **Endpoints**:
  - `POST /send-otp`: OTP sending via OTPless service
  - `POST /verify-otp`: OTP verification with JWT token generation
  - `POST /register`: User registration with automatic JWT issuance
- **Features**: 
  - OTPless integration for phone-based authentication
  - JWT token generation with comprehensive claims
  - User existence checking and database integration
  - Graceful error handling with fallback responses

#### `chat.py` - Conversation Management
- **Endpoints**:
  - `GET /conversations/{user_id}`: Retrieve user conversations
  - `GET /messages/{conversation_id}`: Get conversation messages
  - `GET /messages/by-thread/{thread_id}`: Thread-based message retrieval
- **Features**: Conversation history management, message threading

#### `health.py` - Health Check Endpoints
- **Endpoints**:
  - `GET /health`: Comprehensive system health check
  - `GET /health/liveness`: Basic liveness probe
  - `GET /health/readiness`: Service readiness verification
- **Features**: 
  - Redis connection testing
  - Database connectivity validation
  - WebSocket connection monitoring
  - External service health checks

#### `threads.py` - Thread Management
- **Endpoints**:
  - `GET /{user_id}`: Get user threads
  - `GET /{thread_id}/messages`: Thread message retrieval
- **Features**: OpenAI thread management, conversation organization

#### `websockets.py` - Real-time Communication
- **Size**: Most comprehensive WebSocket implementation
- **Endpoints**:
  - `WS /ws/assistant/{user_id}`: Main WebSocket endpoint for astrology assistant
- **Features**:
  - JWT authentication with graceful fallback
  - Pydantic input validation (RISK-003 mitigation)
  - Message length validation (DoS protection)
  - Feature flags for gradual rollout
  - Connection rate limiting
  - Comprehensive error handling and logging
  - User identification and authorization

## Interaction with Other Folders

### `/app/core/` Integration
- **Configuration**: Settings injection for external service configuration
- **Error Handling**: Custom exception handling and HTTP status mapping
- **Security**: JWT secret management and authentication policies
- **Events**: Application lifecycle integration

### `/app/services/` Integration
- **Business Logic**: All API endpoints delegate to service layer
- **Service Injection**: Dependency injection pattern for service access
- **Data Processing**: Chart generation, conversation management, user services
- **Cache Integration**: Redis caching for performance optimization

### `/app/utils/` Integration
- **JWT Handling**: Token creation, verification, and validation
- **Logging**: Structured logging for monitoring and debugging
- **Token Optimization**: API token usage monitoring and optimization

## Important Dependencies

### Internal Dependencies
- **FastAPI**: Web framework for REST API and WebSocket support
- **Pydantic**: Data validation and serialization
- **Application Services**: Business logic layer integration
- **Core Configuration**: Settings and security management

### External Libraries
- **Supabase**: Database operations and user management
- **OpenAI**: AI assistant integration and conversation management
- **Redis**: Caching and session management
- **OTPless**: Phone-based authentication service
- **httpx**: HTTP client for external API calls
- **python-jose**: JWT token handling and cryptography

## Common Practices

### API Design Patterns
- **RESTful Design**: Standard HTTP methods and status codes
- **Dependency Injection**: FastAPI's dependency system for clean architecture
- **Pydantic Validation**: Type-safe request/response handling
- **Error Standardization**: Consistent error response format

### Authentication and Security
- **JWT-Based Authentication**: Secure token-based auth system
- **Feature Flags**: Gradual rollout of authentication features
- **Input Validation**: Comprehensive validation to prevent injection attacks
- **Rate Limiting**: DoS protection and fair usage enforcement

### WebSocket Management
- **Connection Management**: Scalable connection handling with Redis
- **Message Validation**: Real-time input validation and sanitization
- **Error Handling**: Graceful error handling and recovery
- **Authentication Integration**: JWT-based WebSocket authentication

### Performance Optimization
- **Caching**: Redis-based response and data caching
- **Connection Pooling**: Efficient database and external service connections
- **Async Processing**: Non-blocking request handling
- **Token Optimization**: API usage monitoring and optimization

## Key Notes for Knowledge Transfer

### Critical Understanding Points

#### Authentication Flow
1. **OTP Authentication**: Phone-based OTP via OTPless service
2. **JWT Generation**: Automatic token creation after successful authentication
3. **WebSocket Auth**: JWT token validation for real-time connections
4. **Feature Flags**: Gradual rollout with backward compatibility

#### WebSocket Architecture
- **Scalable Connections**: Redis-backed connection management for horizontal scaling
- **Input Validation**: Security-first message validation
- **User Context**: JWT-based user identification in real-time messages
- **Error Recovery**: Graceful handling of connection failures

#### API Security
- **Input Validation**: Pydantic-based validation prevents injection attacks
- **Rate Limiting**: Configurable rate limits for DoS protection
- **Authentication Layers**: Multiple authentication methods (API keys, JWT)
- **Error Sanitization**: Secure error responses without sensitive data exposure

### Integration Points
- **OTPless Service**: External authentication provider integration
- **OpenAI Assistants**: AI conversation management and threading
- **Supabase Database**: User data and conversation persistence
- **Redis Cache**: Performance optimization and session management

### Operational Considerations
- **Monitoring**: Comprehensive health checks and logging
- **Scalability**: Designed for 1000+ concurrent users
- **Feature Rollout**: Feature flags for safe production deployment
- **Error Handling**: Structured error responses with proper logging

### Development Workflow
- **API Documentation**: Automatic OpenAPI/Swagger documentation
- **Type Safety**: Pydantic models for compile-time validation
- **Testing Support**: Dependency injection enables easy unit testing
- **Development Tools**: FastAPI's built-in debugging and documentation tools

### Security Best Practices
- **No Credential Exposure**: Environment-based configuration only
- **Secure Token Handling**: Proper JWT implementation with expiration
- **Input Sanitization**: All inputs validated and sanitized
- **Audit Logging**: Comprehensive request/response logging for security monitoring

This API layer provides a production-ready, secure, and scalable interface for the Astro Ratan application with comprehensive authentication, real-time communication, and integration with all necessary external services.
