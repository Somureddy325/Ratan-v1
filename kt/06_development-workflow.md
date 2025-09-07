# Development Workflow and Processes

## Development Flow Overview

The Astro Ratan project follows a structured development workflow emphasizing code quality, testing, and incremental deployment. The architecture supports rapid development while maintaining production stability through comprehensive testing and feature flags.

## Git Workflow and Branching Strategy

### Branch Structure
```
main (production)
├── develop (integration)
├── feature/authentication-enhancement
├── feature/chart-interpreter-optimization
├── hotfix/websocket-connection-fix
└── release/v1.2.0
```

### Branching Conventions
- **`main`**: Production-ready code, always deployable
- **`develop`**: Integration branch for feature testing
- **`feature/`**: New features and enhancements
- **`hotfix/`**: Critical production fixes
- **`release/`**: Release preparation and staging

### Commit Message Standards
```bash
# Feature commits
feat: add JWT authentication for WebSocket connections
feat(api): implement rate limiting middleware
feat(services): add D9 chart interpretation

# Bug fixes
fix: resolve Redis connection timeout issues
fix(websocket): handle connection cleanup properly
fix(auth): validate JWT token expiration

# Documentation
docs: update API endpoint documentation
docs(setup): add Docker deployment guide

# Refactoring
refactor: optimize chart generation pipeline
refactor(cache): improve Redis connection pooling

# Tests
test: add unit tests for JWT handler
test(integration): WebSocket authentication flow

# Build/CI
build: update Docker base image to Python 3.12
ci: add automated testing workflow
```

## Code Development Process

### 1. Feature Development Lifecycle

#### Phase 1: Planning and Design
```bash
# Create feature branch
git checkout develop
git pull origin develop
git checkout -b feature/new-astrology-feature

# Document feature requirements
# Update relevant .md files in kt/ folder
# Create or update API documentation
```

#### Phase 2: Implementation
```python
# Follow established patterns
# Example: Adding new chart interpreter

# 1. Create service in app/services/
class NewChartInterpreter(BaseMiniInterpreter):
    async def interpret(self, user_id: str, chart_data: dict) -> str:
        # Implementation with proper error handling
        pass

# 2. Add API endpoint in app/api/routes/
@router.get("/charts/new-chart/{user_id}")
async def get_new_chart_interpretation(user_id: str):
    # Implementation with proper validation
    pass

# 3. Update dependencies in app/api/dependencies.py
async def get_new_chart_service():
    return NewChartInterpreter()

# 4. Add tests in tests/
async def test_new_chart_interpreter():
    # Comprehensive test coverage
    pass
```

#### Phase 3: Code Quality Assurance
```bash
# Run code quality tools
black app/ tests/                    # Code formatting
isort app/ tests/                    # Import sorting
flake8 app/ tests/                   # Linting
mypy app/                           # Type checking

# Run tests
pytest tests/ -v --cov=app         # Unit tests with coverage
pytest tests/integration/ -v        # Integration tests

# Manual testing
python main.py                      # Start development server
# Test endpoints using Postman or curl
# Test WebSocket connections
```

#### Phase 4: Review and Integration
```bash
# Commit changes
git add .
git commit -m "feat: add new astrology chart interpreter"

# Push feature branch
git push origin feature/new-astrology-feature

# Create Pull Request
# - Add comprehensive description
# - Link related issues
# - Request code review
# - Ensure CI/CD passes
```

### 2. Code Review Process

#### Review Checklist
- **Functionality**: Does the code work as intended?
- **Code Quality**: Follows project conventions and patterns?
- **Performance**: Efficient algorithms and resource usage?
- **Security**: No security vulnerabilities or credential exposure?
- **Testing**: Adequate test coverage and edge cases?
- **Documentation**: Code comments and API documentation updated?
- **Error Handling**: Proper exception handling and user feedback?

#### Review Standards
```python
# Good: Proper error handling and logging
async def generate_chart(user_id: str) -> Dict[str, Any]:
    try:
        user = await get_user_service().get_user(user_id)
        if not user:
            raise NotFoundError(f"User {user_id} not found")
        
        chart_data = await astro_engine.generate_natal_chart(user.birth_data)
        logger.info(f"Chart generated successfully for user {user_id}")
        return chart_data
        
    except AstroEngineError as e:
        logger.error(f"Chart generation failed for user {user_id}: {str(e)}")
        raise ChartError(f"Failed to generate chart: {str(e)}")

# Bad: No error handling or logging
async def generate_chart(user_id: str):
    user = await get_user_service().get_user(user_id)
    return await astro_engine.generate_natal_chart(user.birth_data)
```

## Testing Strategy

### 1. Test Pyramid Structure

#### Unit Tests (70%)
```python
# app/services/astro_engine/test_client.py
@pytest.mark.asyncio
async def test_astro_engine_client_natal_chart():
    client = AstroEngineClient()
    birth_data = {
        "user_name": "Test User",
        "birth_date": "1990-01-01",
        "birth_time": "12:00",
        "latitude": 28.6139,
        "longitude": 77.2090,
        "timezone_offset": 5.5
    }
    
    chart = await client.generate_natal_chart(birth_data)
    
    assert chart is not None
    assert "planetary_positions" in chart
    assert "houses" in chart

# Mock external dependencies
@pytest.fixture
def mock_astro_engine():
    with patch('app.services.astro_engine.client.httpx.AsyncClient') as mock:
        mock.return_value.post.return_value.json.return_value = {
            "planetary_positions": {},
            "houses": {}
        }
        yield mock
```

#### Integration Tests (20%)
```python
# tests/integration/test_chart_flow.py
@pytest.mark.asyncio
async def test_complete_chart_generation_flow():
    # Test entire chart generation pipeline
    user_id = "test_user_123"
    
    # 1. Initialize session
    session = await initialize_session(user_id)
    assert session["user_id"] == user_id
    
    # 2. Generate chart
    chart = await get_or_generate_natal_chart(user_id)
    assert chart is not None
    
    # 3. Generate interpretation
    interpretation = await NatalMiniInterpreter().interpret(user_id)
    assert len(interpretation) > 100
    
    # 4. Verify caching
    cached_chart = await get_or_generate_natal_chart(user_id)
    assert cached_chart == chart
```

#### End-to-End Tests (10%)
```python
# tests/e2e/test_websocket_flow.py
@pytest.mark.asyncio
async def test_websocket_conversation_flow():
    # Test complete user conversation via WebSocket
    async with websockets.connect("ws://localhost:8000/api/ws/assistant/test_user") as websocket:
        # Send question
        await websocket.send(json.dumps({
            "question": "What does my natal chart say about my career?"
        }))
        
        # Receive response
        response = await websocket.recv()
        data = json.loads(response)
        
        assert data["status"] == "success"
        assert "career" in data["data"]["reply"].lower()
        assert len(data["data"]["reply"]) > 200
```

### 2. Test Data Management

#### Test Fixtures
```python
# tests/conftest.py
@pytest.fixture
async def test_user():
    return {
        "user_id": "test_user_123",
        "phone_number": "+1234567890",
        "birth_data": {
            "user_name": "Test User",
            "birth_date": "1990-01-01",
            "birth_time": "12:00",
            "latitude": 28.6139,
            "longitude": 77.2090,
            "timezone_offset": 5.5
        }
    }

@pytest.fixture
async def mock_chart_data():
    return {
        "planetary_positions": {
            "sun": {"sign": "Capricorn", "degree": 10.5},
            "moon": {"sign": "Cancer", "degree": 22.3}
        },
        "houses": {
            "1": {"sign": "Aries", "lord": "Mars"}
        }
    }
```

#### Database Testing
```python
# Use separate test database
@pytest.fixture(scope="session")
async def test_db():
    # Create test database connection
    conn = await asyncpg.connect(TEST_DATABASE_URL)
    
    # Run migrations
    await conn.execute(open("sql/create_table_only.sql").read())
    
    yield conn
    
    # Cleanup
    await conn.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    await conn.close()
```

## Continuous Integration/Continuous Deployment (CI/CD)

### 1. GitHub Actions Workflow

#### Test Automation
```yaml
# .github/workflows/test.yml
name: Test Suite
on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      redis:
        image: redis:7
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.12'
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
    
    - name: Run tests
      run: |
        pytest --cov=app --cov-report=xml
    
    - name: Upload coverage
      uses: codecov/codecov-action@v3
```

#### Code Quality Checks
```yaml
# .github/workflows/quality.yml
name: Code Quality
on: [push, pull_request]

jobs:
  quality:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.12'
    
    - name: Install tools
      run: |
        pip install black isort flake8 mypy
    
    - name: Check formatting
      run: |
        black --check app/ tests/
        isort --check-only app/ tests/
    
    - name: Lint code
      run: |
        flake8 app/ tests/
    
    - name: Type check
      run: |
        mypy app/
```

### 2. Deployment Pipeline

#### Staging Deployment
```yaml
# .github/workflows/deploy-staging.yml
name: Deploy to Staging
on:
  push:
    branches: [develop]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    
    - name: Build Docker image
      run: |
        docker build -t astro-ratan:staging .
    
    - name: Deploy to staging
      run: |
        # Deploy to staging environment
        docker-compose -f docker-compose.staging.yml up -d
    
    - name: Run smoke tests
      run: |
        # Basic health checks
        curl -f http://staging.astroratan.com/health
```

#### Production Deployment
```yaml
# .github/workflows/deploy-production.yml
name: Deploy to Production
on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
    steps:
    - name: Deploy with zero downtime
      run: |
        # Blue-green deployment strategy
        docker-compose -f docker-compose.prod.yml up -d
```

## Feature Flag Management

### 1. Feature Flag Implementation
```python
# app/core/config.py
class Settings:
    # Feature flags for gradual rollout
    WEBSOCKET_AUTH_ENABLED: bool = os.getenv("WEBSOCKET_AUTH_ENABLED", "false").lower() == "true"
    NEW_CHART_INTERPRETER_ENABLED: bool = os.getenv("NEW_CHART_INTERPRETER_ENABLED", "false").lower() == "true"
    ADVANCED_CACHING_ENABLED: bool = os.getenv("ADVANCED_CACHING_ENABLED", "true").lower() == "true"

# Usage in services
async def get_chart_interpretation(user_id: str, chart_type: str):
    if settings.NEW_CHART_INTERPRETER_ENABLED:
        return await new_interpreter.interpret(user_id, chart_type)
    else:
        return await legacy_interpreter.interpret(user_id, chart_type)
```

### 2. Rollout Strategy
```bash
# Phase 1: Enable for 5% of users
WEBSOCKET_AUTH_ROLLOUT_PERCENTAGE=5

# Phase 2: Increase to 25%
WEBSOCKET_AUTH_ROLLOUT_PERCENTAGE=25

# Phase 3: Full rollout
WEBSOCKET_AUTH_ENABLED=true
WEBSOCKET_AUTH_ROLLOUT_PERCENTAGE=100
```

## Performance Monitoring and Optimization

### 1. Performance Metrics
```python
# app/utils/performance.py
import time
import logging
from functools import wraps

def monitor_performance(operation_name: str):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time
                logger.info(f"{operation_name} completed in {duration:.2f}s")
                return result
            except Exception as e:
                duration = time.time() - start_time
                logger.error(f"{operation_name} failed after {duration:.2f}s: {str(e)}")
                raise
        return wrapper
    return decorator

# Usage
@monitor_performance("chart_generation")
async def generate_natal_chart(birth_data: dict):
    # Chart generation logic
    pass
```

### 2. Database Query Optimization
```python
# Monitor slow queries
async def get_user_with_charts(user_id: str):
    # Bad: N+1 query problem
    user = await db.get_user(user_id)
    for chart_type in chart_types:
        chart = await db.get_chart(user_id, chart_type)
    
    # Good: Single query with joins
    user_with_charts = await db.execute("""
        SELECT u.*, c.chart_type, c.chart_data
        FROM users u
        LEFT JOIN charts c ON u.user_id = c.user_id
        WHERE u.user_id = $1
    """, user_id)
```

## Error Handling and Debugging

### 1. Error Tracking
```python
# app/utils/error_tracking.py
import logging
import traceback
from typing import Optional

class ErrorTracker:
    @staticmethod
    def log_error(error: Exception, context: Optional[dict] = None):
        logger.error(f"Error: {str(error)}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        if context:
            logger.error(f"Context: {context}")
        
        # In production, send to error tracking service
        # sentry_sdk.capture_exception(error)

# Usage in services
try:
    result = await some_operation()
except Exception as e:
    ErrorTracker.log_error(e, {"user_id": user_id, "operation": "chart_generation"})
    raise
```

### 2. Debugging Tools
```python
# Development debugging utilities
async def debug_chart_generation(user_id: str):
    logger.debug(f"Starting chart generation for user {user_id}")
    
    # Add debug breakpoints
    import pdb; pdb.set_trace()  # Remove before commit
    
    # Log intermediate results
    birth_data = await get_birth_data(user_id)
    logger.debug(f"Birth data: {birth_data}")
    
    chart = await astro_engine.generate_chart(birth_data)
    logger.debug(f"Generated chart: {chart}")
```

## Documentation Workflow

### 1. API Documentation
```python
# Keep API documentation up to date
@router.post("/charts/generate", response_model=ChartResponse)
async def generate_chart(
    request: ChartRequest,
    user_id: str = Depends(get_current_user)
) -> ChartResponse:
    """
    Generate astrological chart for user.
    
    Args:
        request: Chart generation parameters
        user_id: Authenticated user identifier
    
    Returns:
        Generated chart data with interpretations
    
    Raises:
        ChartError: If chart generation fails
        NotFoundError: If user not found
    """
    pass
```

### 2. Knowledge Transfer Documentation
```bash
# Update KT documentation after significant changes
# Files to maintain:
kt/01_project-structure.md      # Overall architecture
kt/02_app-core.md              # Core configuration changes
kt/03_app-api.md               # API layer updates
kt/04_app-services.md          # Service layer changes
kt/05_setup-guide.md           # Setup procedure updates
kt/06_development-workflow.md  # This file
```

This development workflow ensures maintainable, high-quality code with proper testing, monitoring, and documentation practices suitable for a production astrology application.
