# AI Editor Usage Documentation

## Overview

This document provides comprehensive guidance for AI-powered development using GitHub Copilot, ChatGPT, and other AI coding assistants within the Astro Ratan project. It covers best practices, prompt engineering, code generation strategies, and integration workflows.

## AI-Assisted Development Workflow

### 1. Project Context Setup

#### Initial Context Sharing
When starting with any AI assistant, provide comprehensive project context:

```
I'm working on the Astro Ratan project - an astrological chart interpretation service built with:
- FastAPI (Python 3.12)
- Supabase PostgreSQL database
- Redis for caching and WebSocket scaling
- OpenAI for AI-powered chart interpretations
- Docker deployment
- WebSocket real-time chat interface

Current task: [Describe your specific task]
Relevant files: [List key files]
```

#### Codebase Mapping
```
Project Structure Context:
- app/core/ : Configuration, security, error handling
- app/api/ : REST endpoints, WebSocket handlers
- app/services/ : Business logic, AI integration
- charts_data/ : Sample chart data and schemas
- tests/ : Comprehensive test suites
- sql/ : Database schemas and migrations
```

### 2. GitHub Copilot Integration

#### Copilot Configuration
```json
// .vscode/settings.json
{
    "github.copilot.enable": {
        "python": true,
        "javascript": true,
        "typescript": true,
        "markdown": true,
        "sql": true
    },
    "github.copilot.advanced": {
        "length": 500,
        "temperature": 0.1,
        "top_p": 1
    }
}
```

#### Effective Comment Patterns

**Service Implementation**:
```python
# TODO: Create a WebSocket message handler that:
# 1. Validates incoming message format using Pydantic
# 2. Extracts user context from JWT token
# 3. Routes to appropriate chart service based on message type
# 4. Returns structured response with error handling
async def handle_websocket_message(message: dict, websocket: WebSocket, user_id: str) -> dict:
```

**Database Operations**:
```python
# TODO: Implement database service method that:
# - Fetches user's interpreted charts from PostgreSQL
# - Uses optimized query with proper indexing
# - Returns results with pagination support
# - Includes error handling for connection issues
async def get_user_interpreted_charts(user_id: str, limit: int = 10, offset: int = 0) -> List[dict]:
```

**API Endpoint Design**:
```python
# TODO: Create FastAPI endpoint that:
# - Accepts chart generation request with validation
# - Checks Redis cache first for existing charts
# - Calls AstroEngine API if cache miss
# - Stores result in database and cache
# - Returns formatted response with proper status codes
@router.post("/generate-chart")
async def generate_chart_endpoint(request: ChartRequest, current_user: User = Depends(get_current_user)):
```

### 3. Prompt Engineering Strategies

#### Code Generation Prompts

**Complex Service Implementation**:
```
Generate a Python service class for chart interpretation with these requirements:

Context: FastAPI app with async/await, Pydantic models, error handling
Purpose: Integrate with OpenAI Assistant API for astrological chart analysis
Features needed:
1. Initialize OpenAI client with API key from environment
2. Create conversation thread for user context
3. Send chart data to assistant with structured prompt
4. Parse and validate AI response
5. Store interpretation in PostgreSQL database
6. Handle rate limiting and API errors
7. Include comprehensive logging

Follow patterns from existing services in app/services/
Use async methods throughout
Include proper type hints and docstrings
```

**Database Schema Design**:
```
Create a PostgreSQL table schema for storing user chart preferences:

Requirements:
- User ID foreign key to users table
- Chart type preferences (natal, d9, d10, etc.)
- Default chart settings (house system, ayanamsa)
- Notification preferences
- Created/updated timestamps
- Proper indexing for performance

Include:
- CREATE TABLE statement
- Appropriate constraints and foreign keys
- Performance indexes
- Update trigger for timestamps

Follow patterns from sql/ directory
```

**Test Case Generation**:
```
Generate comprehensive pytest test cases for the chart interpretation service:

Test coverage needed:
1. Successful chart interpretation flow
2. OpenAI API error handling
3. Invalid chart data validation
4. Database storage verification
5. Caching behavior testing
6. Rate limiting scenarios
7. WebSocket integration tests

Use existing test patterns from tests/ directory
Include fixtures for mock data
Test both success and failure scenarios
Follow AAA pattern (Arrange, Act, Assert)
```

#### Debugging Assistance Prompts

**Error Investigation**:
```
I'm getting this error in my FastAPI application:

Error: [paste exact error message]
Context: [describe what you were doing]
Code involved: [paste relevant code]

This is part of the Astro Ratan project using:
- FastAPI with async/await
- Supabase PostgreSQL
- Redis for caching
- OpenAI API integration

Please help me:
1. Identify the root cause
2. Suggest a fix
3. Recommend prevention strategies
4. Identify related issues to check
```

**Performance Optimization**:
```
This query/function is performing slowly in production:

[Paste code or query]

Performance context:
- Database: PostgreSQL with [X] records
- Typical load: [Y] requests/minute
- Current response time: [Z]ms
- Target response time: <50ms

Please analyze and suggest:
1. Query optimization techniques
2. Indexing strategies
3. Caching opportunities
4. Code-level improvements
5. Architecture changes if needed
```

### 4. Code Review with AI

#### Pre-commit Review Process

**Security Review Prompt**:
```
Please review this code for security vulnerabilities:

[Paste code]

Focus on:
1. SQL injection possibilities
2. XSS vulnerabilities
3. Authentication/authorization issues
4. Input validation gaps
5. Environment variable exposure
6. Error message information leakage

This is part of a production FastAPI application handling user data.
```

**Performance Review Prompt**:
```
Analyze this code for performance issues:

[Paste code]

Context: High-traffic astrological service with WebSocket connections
Look for:
1. Inefficient database queries
2. Memory leaks
3. Blocking operations in async code
4. Unnecessary API calls
5. Caching opportunities
6. Scalability bottlenecks
```

**Code Quality Review**:
```
Review this code for maintainability and best practices:

[Paste code]

Evaluate:
1. Code structure and organization
2. Error handling completeness
3. Type hints and documentation
4. Testing coverage gaps
5. Compliance with project patterns
6. Potential refactoring opportunities

Project uses FastAPI, async/await, Pydantic, and follows clean architecture principles.
```

### 5. Architecture Design with AI

#### System Design Consultation

**Feature Planning Prompt**:
```
I need to implement real-time chart sharing between users in the Astro Ratan app.

Current architecture:
- FastAPI backend with WebSocket support
- Redis for connection management
- PostgreSQL for data storage
- JWT authentication

Requirements:
- Users can share charts with specific friends
- Real-time notifications when charts are shared
- Permission-based access control
- Activity feed for shared charts

Please suggest:
1. Database schema changes needed
2. API endpoint design
3. WebSocket message protocols
4. Security considerations
5. Implementation phases
6. Testing strategies
```

**Scaling Strategy Prompt**:
```
The Astro Ratan app needs to scale from 100 to 10,000 concurrent users.

Current stack:
- Single FastAPI instance
- Supabase PostgreSQL
- Redis for caching
- Docker deployment

Bottlenecks identified:
- WebSocket connection limits
- Database query performance
- OpenAI API rate limits
- Memory usage for chart data

Design a scaling strategy including:
1. Horizontal scaling approach
2. Database optimization
3. Load balancing strategy
4. Caching improvements
5. API rate limit handling
6. Monitoring and alerting setup
```

### 6. Testing and Quality Assurance

#### Test Generation with AI

**Comprehensive Test Suite Prompt**:
```
Generate a complete test suite for this FastAPI service:

[Paste service code]

Include tests for:
1. Happy path scenarios
2. Edge cases and error conditions
3. Integration with external APIs
4. Database operations
5. WebSocket functionality
6. Authentication and authorization
7. Performance under load

Use pytest, asyncio, and mocking where appropriate.
Follow existing test patterns in the tests/ directory.
```

**Load Testing Script Generation**:
```
Create a load testing script for the Astro Ratan WebSocket chat feature:

Requirements:
- Simulate 1000 concurrent users
- Test chart interpretation requests
- Measure response times and throughput
- Monitor memory and CPU usage
- Generate performance reports

Use tools like pytest-asyncio, websockets, and appropriate monitoring libraries.
```

### 7. Documentation Generation

#### API Documentation Prompt**:
```
Generate comprehensive API documentation for these endpoints:

[Paste FastAPI router code]

Include:
1. Endpoint descriptions and use cases
2. Request/response schemas with examples
3. Authentication requirements
4. Error codes and handling
5. Rate limiting information
6. Usage examples in multiple languages

Format as OpenAPI/Swagger compatible documentation.
```

**Code Documentation Prompt**:
```
Add comprehensive docstrings to this code following Google style:

[Paste code]

Include:
1. Function/class purpose and behavior
2. Parameter descriptions with types
3. Return value documentation
4. Usage examples
5. Exception documentation
6. Performance considerations

Ensure compatibility with Sphinx documentation generation.
```

### 8. Best Practices for AI-Assisted Development

#### Effective AI Collaboration

**Context Preservation**:
```python
# Always provide context in code comments for AI assistance
class ChartInterpreter:
    """
    Astrological chart interpretation service using OpenAI Assistant API.
    
    This service is part of the Astro Ratan application and handles:
    - Chart data processing and validation
    - OpenAI API integration for interpretations
    - Result caching and storage
    - Error handling and retry logic
    
    Used by: WebSocket chat handlers, REST API endpoints
    Dependencies: OpenAI client, Redis cache, PostgreSQL database
    """
```

**Incremental Development**:
```python
# Break complex features into AI-manageable chunks
# Phase 1: Basic chart interpretation
# Phase 2: Add caching layer
# Phase 3: Implement retry logic
# Phase 4: Add monitoring and logging

# TODO with AI: Implement Phase 1 - basic chart interpretation
async def interpret_chart_basic(chart_data: dict) -> dict:
    """
    Basic chart interpretation without caching or retry logic.
    AI Assistant: Help implement OpenAI API integration here.
    """
    pass
```

**Code Review Integration**:
```python
# Use AI for pre-commit code review
def submit_for_ai_review(code_changes: str) -> str:
    """
    Submit code changes for AI review before committing.
    
    Prompt template:
    "Review this FastAPI code for security, performance, and maintainability.
    Focus on async/await patterns, error handling, and database operations.
    Project context: Astrological service with WebSocket real-time features."
    """
    return ai_review_prompt.format(code=code_changes)
```

#### Quality Gates

**AI-Assisted Quality Checklist**:
1. **Security Review**: SQL injection, XSS, authentication
2. **Performance Analysis**: Query optimization, caching, async patterns
3. **Error Handling**: Comprehensive exception coverage
4. **Type Safety**: Complete type hints and validation
5. **Testing**: Unit, integration, and load tests
6. **Documentation**: Code comments, API docs, README updates

### 9. Troubleshooting AI Development Issues

#### Common AI Assistance Challenges

**Context Loss Prevention**:
```
When working on complex features, maintain context by:
1. Creating detailed issue descriptions
2. Maintaining conversation history
3. Providing file structure context
4. Referencing related code patterns
5. Including error logs and stack traces
```

**Code Quality Maintenance**:
```
Ensure AI-generated code meets project standards:
1. Review all AI suggestions before implementation
2. Test thoroughly in development environment
3. Follow established coding conventions
4. Integrate with existing error handling patterns
5. Maintain consistent naming and structure
```

**Integration Verification**:
```
Validate AI-generated code integration:
1. Check compatibility with existing services
2. Verify database schema alignment
3. Test API contract compliance
4. Validate security implementations
5. Confirm performance characteristics
```

### 10. Future AI Development Strategies

#### Emerging AI Tools Integration

**Advanced Code Generation**:
- Multi-file feature implementation
- Architecture pattern suggestions
- Automated test generation
- Performance optimization recommendations

**Intelligent Code Review**:
- Security vulnerability detection
- Performance bottleneck identification
- Best practice compliance checking
- Technical debt assessment

**Predictive Development**:
- Feature complexity estimation
- Risk assessment for changes
- Scalability impact analysis
- Maintenance effort prediction

This AI editor usage guide provides a comprehensive framework for leveraging AI assistance effectively within the Astro Ratan development workflow, ensuring high-quality, secure, and maintainable code generation.
