# App Core Module Documentation

## Purpose of the Core Module

The `app/core/` folder contains the foundational configuration, error handling, security, and application lifecycle management for the entire Astro Ratan application. This module establishes the base infrastructure that all other application layers depend on.

## File Breakdown

### `config.py` - Central Configuration Management
**Role**: Unified configuration management with environment-aware settings

**Key Responsibilities**:
- Environment variable loading and validation
- Database connection settings (Supabase/PostgreSQL)
- External API configurations (OpenAI, Astro Engine)
- JWT authentication and WebSocket security settings
- Redis caching and connection pool configuration
- Rate limiting and token optimization parameters
- Feature flags for phased rollouts and backward compatibility

**Configuration Categories**:
- **API Settings**: Project metadata, CORS origins, rate limits
- **Database**: Primary DB and Supabase configurations with security-first approach
- **AI Integration**: OpenAI API key, model selection, assistant ID
- **Astro Engine**: External astrological calculation service
- **Authentication**: JWT settings with algorithm, expiration, issuer
- **WebSocket Security**: Authentication flags, validation, connection limits
- **Redis Cache**: Connection pooling, TTL settings, health checks
- **Scaling Settings**: Connection management for high-concurrency scenarios

**Security Features**:
- No default fallbacks for sensitive credentials
- Environment-aware feature flags for safe rollouts
- Input validation settings with DoS protection
- Connection pooling for production scaling

### `errors.py` - Exception Hierarchy and Error Handling
**Role**: Centralized error management with domain-specific exceptions

**Custom Exception Classes**:
- **`AstroRatanError`**: Base application exception
- **`SupabaseError`**: Database-related errors
- **`AstroEngineError`**: External astro service errors
- **`OpenAIError`**: AI service integration errors
- **`ChartError`**: Astrological chart processing errors
- **`NotFoundError`**: Resource not found errors
- **`ValidationError`**: Data validation failures

**Error Handling Strategy**:
- HTTP status code mapping for each error type
- Structured error responses with type identification
- FastAPI HTTPException conversion
- Detailed error context for debugging

### `events.py` - Application Lifecycle Management
**Role**: FastAPI startup and shutdown event coordination

**Startup Process**:
1. Initialize Supabase client connection
2. Configure OpenAI client with API key validation
3. Perform Astro Engine health check
4. Store clients in application state for dependency injection
5. Log initialization status for monitoring

**Shutdown Process**:
- Graceful resource cleanup
- Connection closure
- Error logging for diagnostic purposes

**Integration Points**:
- Service client initialization
- Health check verification
- Application state management

### `security.py` - Security and Authentication
**Role**: API security, authentication, and access control

**Security Features**:
- **API Key Generation**: Secure token generation using `secrets.token_urlsafe`
- **Environment-Aware Authentication**: Strict production mode, permissive development
- **API Key Verification**: Header-based authentication with request logging
- **Rate Limiting Framework**: Placeholder for future rate limiting implementation

**Security Modes**:
- **Development**: Permissive access for easier development
- **Production**: Strict API key requirement with validation
- **Staging**: Configurable access control

**Request Security**:
- Client IP logging for audit trails
- Header-based API key extraction
- Environment-specific access policies

### `settings.py` - Pydantic-Based Configuration (Alternative)
**Role**: Type-safe configuration management using Pydantic

**Key Features**:
- **Type Validation**: Automatic type conversion and validation
- **Environment Loading**: Direct integration with .env files
- **Field Definitions**: Explicit field configuration with defaults
- **Settings Instance**: Singleton pattern for application-wide access

**Configuration Areas**:
- API and CORS settings
- Database and external service credentials
- OpenAI assistant pool management
- Cache TTL configurations
- Rate limiting parameters

**Comparison with config.py**:
- More type-safe approach using Pydantic
- Better validation and error reporting
- Structured field definitions
- Modern Python configuration pattern

## Interaction with Other Folders

### `/app/api/` Integration
- **Dependencies**: Configuration injection for route handlers
- **Middleware**: Error handling and security validation
- **Models**: Validation error integration

### `/app/services/` Integration
- **Database Services**: Connection settings and credentials
- **Cache Services**: Redis configuration and TTL settings
- **OpenAI Services**: API keys and model configuration
- **Astro Engine**: External service URL and authentication

### `/app/utils/` Integration
- **JWT Handler**: Authentication configuration and secrets
- **Logging**: Log level and formatting configuration
- **Token Optimizer**: Token limits and optimization settings

## Dependencies

### Internal Dependencies
- Environment variable management (dotenv)
- FastAPI application state
- Python secrets module for secure token generation

### External Libraries
- **FastAPI**: Web framework integration
- **Pydantic**: Type validation and settings management
- **python-dotenv**: Environment variable loading
- **Supabase**: Database client initialization
- **OpenAI**: AI service client configuration
- **Redis**: Cache and session management

## Common Practices

### Configuration Management
- **Environment Variables**: All sensitive data from environment
- **Type Safety**: Explicit type conversion with validation
- **Default Values**: Safe defaults for non-sensitive settings
- **Documentation**: Inline comments for all configuration options

### Error Handling
- **Exception Hierarchy**: Domain-specific exception inheritance
- **HTTP Integration**: Automatic FastAPI exception conversion
- **Error Context**: Detailed error information for debugging
- **Logging Integration**: Error logging for monitoring

### Security Practices
- **Credential Management**: No hardcoded secrets
- **Environment Awareness**: Different security levels per environment
- **Audit Logging**: Request and authentication logging
- **Defense in Depth**: Multiple security layers

### Application Lifecycle
- **Service Initialization**: Proper dependency order
- **Health Checks**: Service availability validation
- **Graceful Shutdown**: Resource cleanup and connection closure
- **Error Recovery**: Startup error handling and reporting

## Key Notes for Knowledge Transfer

### Critical Configuration Points
1. **Database Configuration**: Both direct PostgreSQL and Supabase settings available
2. **JWT Security**: Proper secret management and algorithm selection
3. **Feature Flags**: WebSocket authentication and validation toggles
4. **Redis Scaling**: Connection pool settings for high-concurrency deployment
5. **API Integration**: Multiple external service configurations

### Security Considerations
- **Production vs Development**: Different security postures
- **API Key Management**: Secure generation and validation
- **Environment Variables**: Required vs optional settings
- **Authentication Rollout**: Phased deployment with feature flags

### Scaling and Performance
- **Redis Connection Pooling**: Configured for 1000+ concurrent users
- **WebSocket Management**: Connection limits and TTL settings
- **Cache Strategy**: Multiple TTL configurations for different data types
- **Health Monitoring**: Service availability checking

### Error Handling Strategy
- **Structured Errors**: Consistent error response format
- **Domain Separation**: Service-specific error types
- **HTTP Integration**: Proper status code mapping
- **Debugging Support**: Detailed error context

### Development vs Production
- **Configuration Differences**: Environment-aware settings
- **Security Levels**: Strict production, permissive development
- **Feature Rollout**: Gradual deployment with feature flags
- **Monitoring**: Different logging levels per environment

This core module provides the foundation for a production-ready, scalable astrology application with proper security, error handling, and configuration management.
