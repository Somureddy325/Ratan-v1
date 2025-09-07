# Project Structure Documentation

## Project Overview

**Ratan-v1** is a comprehensive astrology application backend system built with FastAPI. It provides AI-powered astrological analysis, chart generation, and real-time user interactions through WebSocket connections. The system integrates with OpenAI for intelligent astrological interpretations and uses Supabase as the primary database with Redis for caching and queue management.

## Complete Folder Tree

```
Ratan-v1/
├── .env.docker                                    # Docker environment configuration
├── .gitignore                                     # Git ignore rules
├── .venv/                                         # Python virtual environment (excluded from analysis)
├── API_KEYS_COMPLETE_GUIDE.md                     # API keys setup documentation
├── AUTHENTICATION_STRATEGY.md                     # Authentication implementation guide
├── CHANGELOG.md                                   # Project version history
├── COMPLETE_DEEP_ANALYSIS.md                      # Comprehensive project analysis
├── DEPLOYMENT_GUIDE.md                            # Deployment instructions
├── DEPLOYMENT_SUCCESS.md                          # Deployment verification
├── Dockerfile                                     # Docker container configuration
├── TECHNICAL_REQUIREMENTS_1000_USERS.md           # Scaling requirements documentation
├── THREAD_COLLISION_FIX_DOCUMENTATION.md          # Thread safety implementation
├── WEBSOCKET_SCALING_IMPLEMENTATION_PLAN.md       # WebSocket scaling strategy
├── api_endpoints_documentation.py                 # API endpoints reference script
├── artillery-real-users.yml                       # Load testing configuration
├── docker-compose.yml                             # Multi-container orchestration
├── empty_files_cleanup.ps1                        # PowerShell cleanup utility
├── enhanced_testing_dashboard.html                # Testing dashboard interface
├── env.sample                                     # Environment variables template
├── final_flush.py                                 # Data cleanup utility
├── main.py                                        # FastAPI application entry point
├── redis_flush_all.py                             # Redis cache management
├── requirements.txt                               # Python dependencies
├── scaling_analysis.py                            # Performance analysis tool
├── test_redis_queue.py                            # Redis queue testing
├── user_ids.csv                                   # Test user data
├── app/                                           # Main application package
│   ├── __init__.py                                # Package initialization
│   ├── __pycache__/                               # Python bytecode cache
│   │   └── __init__.cpython-313.pyc
│   ├── api/                                       # REST API layer
│   │   ├── __init__.py
│   │   ├── dependencies.py                       # Dependency injection setup
│   │   ├── middleware/                            # Request/response middleware
│   │   │   ├── __init__.py
│   │   │   ├── chart_middleware.py                # Chart processing middleware
│   │   │   ├── error_handler.py                  # Global error handling
│   │   │   ├── logging.py                        # Request logging middleware
│   │   │   └── rate_limiter.py                   # API rate limiting
│   │   ├── models/                                # Pydantic data models
│   │   │   ├── __init__.py
│   │   │   ├── chart.py                          # Chart data models
│   │   │   ├── conversation.py                   # Conversation models
│   │   │   ├── user.py                           # User models
│   │   │   └── websocket.py                      # WebSocket message models
│   │   └── routes/                                # API endpoint definitions
│   │       ├── __init__.py
│   │       ├── auth.py                           # Authentication endpoints
│   │       ├── chat.py                           # Chat/conversation endpoints
│   │       ├── health.py                         # Health check endpoints
│   │       ├── threads.py                        # Thread management endpoints
│   │       └── websockets.py                     # WebSocket endpoints
│   ├── core/                                      # Core application configuration
│   │   ├── __pycache__/                          # Python bytecode cache
│   │   │   ├── config.cpython-313.pyc
│   │   │   └── errors.cpython-313.pyc
│   │   ├── config.py                             # Application configuration
│   │   ├── errors.py                             # Custom exception definitions
│   │   ├── events.py                             # Application lifecycle events
│   │   ├── security.py                           # Security utilities
│   │   └── settings.py                           # Settings management
│   ├── services/                                  # Business logic layer
│   │   ├── __init__.py
│   │   ├── __pycache__/                          # Python bytecode cache
│   │   │   └── __init__.cpython-313.pyc
│   │   ├── assistant_logic.py                    # Assistant coordination logic
│   │   ├── chart_orchestrator.py                 # Chart generation orchestration
│   │   ├── chart_utils.py                        # Chart utility functions
│   │   ├── token_monitor.py                      # API token monitoring
│   │   ├── astro_engine/                         # Astrological calculations
│   │   │   ├── __init__.py
│   │   │   ├── asthakavarg.py                    # Ashtakavarga calculations
│   │   │   ├── client.py                         # Astro engine client
│   │   │   ├── dasha.py                          # Dasha period calculations
│   │   │   ├── derived_chart.py                  # Derived chart generation
│   │   │   ├── natal_chart.py                    # Natal chart processing
│   │   │   └── transit_chart.py                  # Transit chart processing
│   │   ├── cache/                                # Caching services
│   │   │   ├── __init__.py
│   │   │   ├── conversation_history_cache.py     # Chat history caching
│   │   │   ├── prompt_fingerprint_cache.py       # Prompt deduplication
│   │   │   ├── redis_service.py                  # Redis connection management
│   │   │   └── response_cache.py                 # Response caching
│   │   ├── chart_interpreter/                    # Chart analysis services
│   │   │   ├── __init__.py
│   │   │   ├── derived_interpreter.py            # Derived chart analysis
│   │   │   ├── interpreter.py                    # Base interpreter
│   │   │   ├── natal_interpreter.py              # Natal chart analysis
│   │   │   └── transit_interpreter.py            # Transit analysis
│   │   ├── dasha/                                # Dasha system services
│   │   │   ├── __init__.py
│   │   │   └── preprocessor.py                   # Dasha data preprocessing
│   │   ├── main_astro_server/                    # External astro service client
│   │   │   ├── __init__.py
│   │   │   └── client.py                         # External API client
│   │   ├── mini_interpreters/                    # Specialized chart interpreters
│   │   │   ├── __init__.py
│   │   │   ├── README.md                         # Mini interpreters documentation
│   │   │   ├── astakavarga_interpreter.py        # Ashtakavarga analysis
│   │   │   ├── base.py                           # Base interpreter class
│   │   │   ├── bhava_interpreter.py              # House analysis
│   │   │   ├── chart_registry.py                 # Chart type registry
│   │   │   ├── d10_interpreter.py                # D-10 chart interpreter
│   │   │   ├── d12_interpreter.py                # D-12 chart interpreter
│   │   │   ├── d2_interpreter.py                 # D-2 chart interpreter
│   │   │   ├── d27_interpreter.py                # D-27 chart interpreter
│   │   │   ├── d3_interpreter.py                 # D-3 chart interpreter
│   │   │   ├── d30_interpreter.py                # D-30 chart interpreter
│   │   │   ├── d4_interpreter.py                 # D-4 chart interpreter
│   │   │   ├── d7_interpreter.py                 # D-7 chart interpreter
│   │   │   ├── d9_interpreter.py                 # D-9 (Navamsa) chart interpreter
│   │   │   ├── dasha_interpreter.py              # Dasha period interpreter
│   │   │   ├── llm_client.py                     # LLM integration client
│   │   │   ├── moon_interpreter.py               # Moon chart interpreter
│   │   │   ├── natal_interpreter.py              # Natal chart interpreter
│   │   │   ├── prompt_builder.py                 # AI prompt construction
│   │   │   ├── transit_interpreter.py            # Transit interpreter
│   │   │   └── utils.py                          # Interpreter utilities
│   │   ├── openai/                               # OpenAI integration services
│   │   │   ├── __init__.py
│   │   │   ├── assistant.py                      # Base assistant class
│   │   │   ├── assistant_provider.py             # Assistant provider
│   │   │   ├── assistant_registery.py            # Assistant registry
│   │   │   ├── astrology_assistant.py            # Main astrology assistant
│   │   │   ├── conversation_orchestrator.py      # Conversation flow management
│   │   │   ├── message_logger.py                 # Message logging
│   │   │   ├── token_utils.py                    # Token management utilities
│   │   │   └── user_session_router.py            # User session routing
│   │   ├── queue/                                # Queue management services
│   │   │   ├── __init__.py
│   │   │   └── redis_queue.py                    # Redis-based queue implementation
│   │   ├── session/                              # Session management
│   │   │   ├── __init__.py
│   │   │   └── bootstrap.py                      # Session initialization
│   │   ├── supabase/                             # Database services
│   │   │   ├── __init__.py
│   │   │   ├── base_service.py                   # Base database service
│   │   │   ├── charts.py                         # Chart data service
│   │   │   ├── client.py                         # Supabase client
│   │   │   ├── conversations_service.py          # Conversation data service
│   │   │   ├── db_utils.py                       # Database utilities
│   │   │   ├── derived.py                        # Derived chart service
│   │   │   ├── derived_charts.py                 # Derived charts management
│   │   │   ├── interpreted_charts_service.py     # Interpreted charts service
│   │   │   ├── messages_service.py               # Message data service
│   │   │   ├── natal.py                          # Natal chart service
│   │   │   ├── threads_service.py                # Thread management service
│   │   │   ├── transit.py                        # Transit data service
│   │   │   ├── users.py                          # User management service
│   │   │   └── users.py.backup                   # Backup user service
│   │   └── websocket/                            # WebSocket services
│   │       ├── __init__.py
│   │       ├── connection_manager.py             # WebSocket connection management
│   │       └── message_handler.py                # WebSocket message handling
│   └── utils/                                     # Utility functions
│       ├── jwt_handler.py                        # JWT token handling
│       ├── logging.py                            # Logging utilities
│       └── token_optimizer.py                    # Token optimization
├── charts_data/                                   # Static chart data
│   ├── astakavarga.json                          # Ashtakavarga data
│   ├── d10.json                                  # D-10 chart data
│   ├── d9.json                                   # D-9 chart data
│   └── dasha.json                                # Dasha period data
├── kt/                                           # Knowledge Transfer documentation
│   ├── 01_project-structure.md                  # This file
│   └── 02_app-core.md                           # Core application documentation
├── scripts/                                      # Utility scripts
│   ├── backup_connections.py                    # Connection backup utility
│   ├── comprehensive_local_test.py              # Local testing script
│   ├── implementation_summary.py                # Implementation summary
│   └── backups/                                 # Backup storage
│       ├── connection_backup_20250826_121103_1756190463.json
│       └── connection_backup_20250826_124355_1756192435.json
├── sql/                                          # Database schema
│   ├── create_indexes.sql                       # Database indexes
│   ├── create_table_only.sql                    # Table creation scripts
│   ├── create_trigger.sql                       # Database triggers
│   └── interpreted_charts_schema.sql            # Chart schema definition
└── tests/                                        # Test suite
    ├── __init__.py
    ├── conftest.py                               # Test configuration
    ├── test_assistant_thread_flow.py            # Assistant flow tests
    ├── test_astrology_assistant.py              # Assistant functionality tests
    ├── test_chart_data_flow.py                  # Chart data flow tests
    ├── test_chart_db_direct.py                  # Chart database tests
    ├── test_conversation_socket.py              # WebSocket conversation tests
    ├── test_conversations_and_messages_service.py # Conversation service tests
    ├── test_core_services.py                    # Core service tests
    ├── test_d9_integration.py                   # D-9 chart integration tests
    ├── test_d9_interpreter.py                   # D-9 interpreter tests
    ├── test_d9_interpreter_real.py              # Real D-9 data tests
    ├── test_dasha_service.py                    # Dasha service tests
    ├── test_db_layer.py                         # Database layer tests
    ├── test_derived_chart_service.py            # Derived chart tests
    ├── test_derived_db.py                       # Derived database tests
    ├── test_derived_generation.py               # Chart generation tests
    ├── test_initialize_session.py               # Session initialization tests
    ├── test_jwt_handler.py                      # JWT handling tests
    ├── test_natal_interpreter.py                # Natal interpreter tests
    ├── test_redis_connection.py                 # Redis connection tests
    ├── test_single_turn_conversation.py         # Single conversation tests
    ├── test_supabase_derived.py                 # Supabase derived tests
    ├── test_transit_interpreter.py              # Transit interpreter tests
    └── mocks/                                    # Test mock objects
        ├── astro_engine_mock.py                 # Astro engine mock
        └── openai_mock.py                       # OpenAI service mock
```

## High-Level Folder Roles

### `/app/` - Main Application Package
**Purpose**: Contains the core FastAPI application with layered architecture
- **api/**: REST API layer with routes, models, and middleware
- **core/**: Application configuration, settings, and core utilities
- **services/**: Business logic layer with specialized services
- **utils/**: Cross-cutting utility functions

### `/charts_data/` - Static Astrological Data
**Purpose**: JSON files containing pre-calculated astrological reference data
- Houses static chart calculations and lookup tables
- Used for chart generation and interpretation validation

### `/kt/` - Knowledge Transfer Documentation
**Purpose**: Comprehensive documentation for project handover
- Structured documentation for understanding project architecture
- Setup guides and operational procedures

### `/scripts/` - Utility Scripts
**Purpose**: Standalone scripts for maintenance and testing
- Backup utilities, testing scripts, and analysis tools
- Development and operational automation

### `/sql/` - Database Schema
**Purpose**: PostgreSQL/Supabase database structure definitions
- Table schemas, indexes, triggers, and constraints
- Database migration and setup scripts

### `/tests/` - Test Suite
**Purpose**: Comprehensive test coverage for all application layers
- Unit tests, integration tests, and mock objects
- Testing configuration and fixtures

## High-Level File Roles

### Configuration Files
- **`main.py`**: FastAPI application entry point and server configuration
- **`requirements.txt`**: Python package dependencies
- **`env.sample`**: Environment variables template
- **`docker-compose.yml`**: Multi-container orchestration for development/deployment
- **`Dockerfile`**: Container image definition

### Documentation Files
- **`API_KEYS_COMPLETE_GUIDE.md`**: API integration setup guide
- **`AUTHENTICATION_STRATEGY.md`**: Authentication implementation details
- **`DEPLOYMENT_GUIDE.md`**: Production deployment instructions
- **`TECHNICAL_REQUIREMENTS_1000_USERS.md`**: Scaling architecture documentation
- **`WEBSOCKET_SCALING_IMPLEMENTATION_PLAN.md`**: Real-time communication scaling strategy

### Testing and Analysis Files
- **`artillery-real-users.yml`**: Load testing configuration
- **`enhanced_testing_dashboard.html`**: Testing results visualization
- **`scaling_analysis.py`**: Performance analysis and bottleneck identification

### Utility Scripts
- **`redis_flush_all.py`**: Redis cache management
- **`final_flush.py`**: Data cleanup utility
- **`api_endpoints_documentation.py`**: API documentation generator

## Project Conventions

### Naming Conventions
- **Folders**: Snake_case with descriptive names
- **Python files**: Snake_case following PEP 8
- **Classes**: PascalCase
- **Functions/Variables**: Snake_case
- **Constants**: UPPER_SNAKE_CASE

### File Extensions and Types
- **`.py`**: Python source code
- **`.md`**: Markdown documentation
- **`.yml/.yaml`**: YAML configuration files
- **`.json`**: JSON data files
- **`.sql`**: SQL database scripts
- **`.html`**: HTML templates/dashboards
- **`.ps1`**: PowerShell scripts

### Architecture Patterns
- **Layered Architecture**: Clear separation between API, services, and data layers
- **Dependency Injection**: Using FastAPI's dependency system
- **Service Layer Pattern**: Business logic encapsulated in service classes
- **Repository Pattern**: Data access abstraction through service classes

### Dependencies and Integration
- **FastAPI**: Web framework for API development
- **Supabase**: Primary database (PostgreSQL-based)
- **Redis**: Caching and queue management
- **OpenAI**: AI-powered astrological interpretations
- **WebSocket**: Real-time user communication
- **Docker**: Containerization for deployment

## Notes for Knowledge Transfer

### Critical Understanding Points
1. **Astrological Domain**: Understanding of Vedic astrology concepts (Dasha, Navamsa, etc.)
2. **AI Integration**: OpenAI assistant pattern with conversation management
3. **Real-time Architecture**: WebSocket connection management and scaling
4. **Caching Strategy**: Multi-layer caching with Redis for performance
5. **Chart Processing**: Complex astrological calculation pipeline

### Key Integration Points
- **External APIs**: OpenAI for AI services, external astro calculation engine
- **Database Design**: Supabase with specific schema for astrological data
- **Queue Management**: Redis-based background processing
- **Authentication**: JWT-based user authentication system

### Operational Considerations
- **Scaling**: Designed for 1000+ concurrent users
- **Performance**: Heavy use of caching and async processing
- **Monitoring**: Token usage monitoring and rate limiting
- **Testing**: Comprehensive test coverage with mock services

This structure supports a production-ready astrology application with AI integration, real-time communication, and scalable architecture designed for high-volume usage.
