# Common Issues and Troubleshooting Guide

## Database and Connection Issues

### Issue: Database Connection Timeouts
**Symptoms**: Application logs show database connection errors, timeouts, or "connection refused" messages.

**Common Causes**:
- Incorrect database credentials in environment variables
- Network connectivity issues to Supabase
- Database server overload or maintenance
- Connection pool exhaustion

**Solutions**:
```bash
# 1. Verify database credentials
python -c "
import os
from dotenv import load_dotenv
load_dotenv()
print(f'DB_HOST: {os.getenv(\"DB_HOST\")}')
print(f'DB_USER: {os.getenv(\"DB_USER\")}')
print(f'DB_NAME: {os.getenv(\"DB_NAME\")}')
# Do not print password for security
"

# 2. Test direct database connection
python -c "
import asyncpg
import asyncio
async def test_db():
    try:
        conn = await asyncpg.connect(
            host='your_host',
            user='your_user', 
            password='your_password',
            database='postgres',
            port=5432
        )
        print('Database connection successful')
        await conn.close()
    except Exception as e:
        print(f'Database connection failed: {e}')
asyncio.run(test_db())
"

# 3. Check Supabase service status
curl -I https://your-project.supabase.co

# 4. Increase connection pool size in production
export DB_MAX_CONNECTIONS=50
export DB_CONNECTION_TIMEOUT=30
```

### Issue: Missing Database Tables
**Symptoms**: SQL errors about missing tables or columns.

**Solutions**:
```bash
# 1. Run database migrations in correct order
# In Supabase SQL editor:
# Step 1: Create tables
\i sql/create_table_only.sql

# Step 2: Create indexes for performance
\i sql/create_indexes.sql

# Step 3: Set up triggers
\i sql/create_trigger.sql

# Step 4: Create interpreted charts schema
\i sql/interpreted_charts_schema.sql

# 2. Verify table creation
SELECT table_name FROM information_schema.tables WHERE table_schema = 'public';

# 3. Check column structure
\d+ users
\d+ charts
\d+ conversations
```

## Redis Cache Issues

### Issue: Redis Connection Failures
**Symptoms**: Application errors related to cache operations, Redis timeouts.

**Solutions**:
```bash
# 1. Test Redis connection
redis-cli ping
# Expected output: PONG

# 2. Check Redis service status
# Windows:
sc query redis

# macOS:
brew services list | grep redis

# Linux:
systemctl status redis

# 3. Test Redis from Python
python -c "
import redis
try:
    r = redis.from_url('redis://localhost:6379/0')
    r.ping()
    print('Redis connection successful')
except Exception as e:
    print(f'Redis connection failed: {e}')
"

# 4. Clear Redis cache if corrupted
redis-cli FLUSHDB

# 5. Check Redis memory usage
redis-cli INFO memory
```

### Issue: Cache Key Conflicts
**Symptoms**: Wrong data returned from cache, inconsistent application behavior.

**Solutions**:
```python
# 1. Use proper cache key namespacing
def generate_cache_key(user_id: str, chart_type: str) -> str:
    return f"chart:{chart_type}:{user_id}:{datetime.now().date()}"

# 2. Clear specific cache patterns
redis-cli KEYS "chart:natal:*" | xargs redis-cli DEL

# 3. Implement cache versioning
def get_cache_key_with_version(base_key: str) -> str:
    return f"v2:{base_key}"
```

## OpenAI Integration Issues

### Issue: OpenAI API Rate Limits
**Symptoms**: HTTP 429 errors, "rate limit exceeded" messages.

**Solutions**:
```python
# 1. Implement exponential backoff
import time
import random
from openai import RateLimitError

async def call_openai_with_retry(prompt: str, max_retries: int = 3):
    for attempt in range(max_retries):
        try:
            response = await openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}]
            )
            return response
        except RateLimitError:
            if attempt < max_retries - 1:
                delay = (2 ** attempt) + random.uniform(0, 1)
                await asyncio.sleep(delay)
            else:
                raise

# 2. Monitor token usage
from app.services.token_monitor import get_token_monitor
monitor = get_token_monitor()
await monitor.log_usage(user_id, tokens_used, cost)

# 3. Check API key and billing
python -c "
from openai import OpenAI
client = OpenAI(api_key='your-key')
print('API key valid')
"
```

### Issue: OpenAI Assistant Not Found
**Symptoms**: Assistant ID errors, assistant not responding.

**Solutions**:
```bash
# 1. Verify assistant ID in environment
echo $OPENAI_ASSISTANT_ID

# 2. Test assistant existence
python -c "
from openai import OpenAI
client = OpenAI()
try:
    assistant = client.beta.assistants.retrieve('your-assistant-id')
    print(f'Assistant found: {assistant.name}')
except Exception as e:
    print(f'Assistant error: {e}')
"

# 3. Create new assistant if needed
python scripts/create_openai_assistant.py
```

## WebSocket Connection Issues

### Issue: WebSocket Connection Drops
**Symptoms**: Frequent disconnections, connection timeouts, messages not received.

**Solutions**:
```python
# 1. Implement connection heartbeat
async def websocket_heartbeat(websocket: WebSocket):
    try:
        while True:
            await asyncio.sleep(30)  # Send ping every 30 seconds
            await websocket.ping()
    except:
        pass  # Connection closed

# 2. Add connection retry logic on client side
const connectWithRetry = (url, maxRetries = 3) => {
    let retries = 0;
    
    const connect = () => {
        const ws = new WebSocket(url);
        
        ws.onclose = () => {
            if (retries < maxRetries) {
                retries++;
                setTimeout(connect, 1000 * retries);
            }
        };
        
        return ws;
    };
    
    return connect();
};

# 3. Check connection limits
python -c "
from app.core.config import settings
print(f'Max connections per user: {settings.WS_MAX_CONNECTIONS_PER_USER}')
print(f'Connection TTL: {settings.WS_CONNECTION_TTL}')
"
```

### Issue: WebSocket Authentication Failures
**Symptoms**: 401 errors on WebSocket connection, authentication required messages.

**Solutions**:
```bash
# 1. Test JWT token validity
python -c "
from app.utils.jwt_handler import verify_jwt_token
token = 'your-jwt-token'
try:
    payload = verify_jwt_token(token)
    print(f'Token valid for user: {payload[\"user_id\"]}')
except Exception as e:
    print(f'Token invalid: {e}')
"

# 2. Check WebSocket authentication settings
echo $WEBSOCKET_AUTH_ENABLED
echo $WEBSOCKET_JWT_REQUIRED

# 3. Test WebSocket connection with token
# JavaScript example:
const ws = new WebSocket('ws://localhost:8000/api/ws/assistant/user123?token=your-jwt-token');
```

## Chart Generation Issues

### Issue: Astro Engine Unavailable
**Symptoms**: Chart generation failures, timeout errors from external service.

**Solutions**:
```bash
# 1. Check Astro Engine health
curl -f https://astro-engine-astro-engine-1052447119554.asia-south1.run.app/health

# 2. Test with sample data
python -c "
from app.services.astro_engine.client import get_astro_engine_client
import asyncio

async def test_astro_engine():
    client = get_astro_engine_client()
    health = await client.check_health()
    print(f'Astro Engine healthy: {health}')

asyncio.run(test_astro_engine())
"

# 3. Implement fallback mechanism
async def get_chart_with_fallback(birth_data: dict):
    try:
        return await astro_engine.generate_natal_chart(birth_data)
    except AstroEngineError:
        # Fall back to cached or simplified chart
        return await get_fallback_chart(birth_data)
```

### Issue: Invalid Birth Data
**Symptoms**: Chart generation errors, validation failures.

**Solutions**:
```python
# 1. Validate birth data format
def validate_birth_data(birth_data: dict) -> bool:
    required_fields = [
        "user_name", "birth_date", "birth_time", 
        "latitude", "longitude", "timezone_offset"
    ]
    
    for field in required_fields:
        if field not in birth_data or not birth_data[field]:
            return False
    
    # Validate date format
    try:
        datetime.strptime(birth_data["birth_date"], "%Y-%m-%d")
    except ValueError:
        return False
    
    return True

# 2. Clean and normalize data
def normalize_birth_data(raw_data: dict) -> dict:
    return {
        "user_name": str(raw_data.get("user_name", "")).strip(),
        "birth_date": raw_data.get("birth_date"),
        "birth_time": raw_data.get("birth_time"),
        "latitude": float(raw_data.get("latitude", 0)),
        "longitude": float(raw_data.get("longitude", 0)),
        "timezone_offset": float(raw_data.get("timezone_offset", 0))
    }
```

## Performance Issues

### Issue: Slow API Response Times
**Symptoms**: High response times, timeouts, poor user experience.

**Solutions**:
```python
# 1. Add performance monitoring
import time
import logging

async def monitor_performance(operation_name: str, func, *args, **kwargs):
    start_time = time.time()
    try:
        result = await func(*args, **kwargs)
        duration = time.time() - start_time
        logging.info(f"{operation_name}: {duration:.2f}s")
        return result
    except Exception as e:
        duration = time.time() - start_time
        logging.error(f"{operation_name} failed after {duration:.2f}s: {e}")
        raise

# 2. Optimize database queries
# Use indexes for frequently queried columns
CREATE INDEX idx_users_phone ON users(phone_number);
CREATE INDEX idx_charts_user_type ON charts(user_id, chart_type);

# 3. Implement query caching
async def get_user_with_cache(user_id: str):
    cache_key = f"user:{user_id}"
    cached_user = await redis_client.get(cache_key)
    
    if cached_user:
        return json.loads(cached_user)
    
    user = await db.get_user(user_id)
    await redis_client.setex(cache_key, 3600, json.dumps(user))
    return user
```

### Issue: High Memory Usage
**Symptoms**: Out of memory errors, slow performance, container restarts.

**Solutions**:
```python
# 1. Monitor memory usage
import psutil
import gc

def log_memory_usage():
    process = psutil.Process()
    memory_info = process.memory_info()
    logging.info(f"Memory usage: {memory_info.rss / 1024 / 1024:.2f} MB")

# 2. Implement memory cleanup
async def cleanup_memory():
    gc.collect()  # Force garbage collection
    
# 3. Optimize data structures
# Use generators instead of lists for large datasets
def process_large_dataset():
    for item in get_data_generator():  # Instead of get_all_data()
        yield process_item(item)

# 4. Set memory limits in Docker
# In docker-compose.yml:
services:
  app:
    deploy:
      resources:
        limits:
          memory: 2G
        reservations:
          memory: 1G
```

## Environment and Configuration Issues

### Issue: Missing Environment Variables
**Symptoms**: Application won't start, configuration errors.

**Solutions**:
```bash
# 1. Check required environment variables
python -c "
import os
required_vars = [
    'DB_HOST', 'DB_USER', 'DB_PASSWORD',
    'OPENAI_API_KEY', 'REDIS_URL', 'JWT_SECRET'
]
missing = [var for var in required_vars if not os.getenv(var)]
if missing:
    print(f'Missing variables: {missing}')
else:
    print('All required variables present')
"

# 2. Validate environment file
cat .env | grep -E '^[A-Z_]+=.+$' | wc -l  # Count valid entries

# 3. Use environment variable validation
from pydantic import BaseSettings, validator

class Settings(BaseSettings):
    db_host: str
    db_password: str
    jwt_secret: str
    
    @validator('jwt_secret')
    def jwt_secret_must_be_long(cls, v):
        if len(v) < 32:
            raise ValueError('JWT secret must be at least 32 characters')
        return v
```

### Issue: Port Conflicts
**Symptoms**: "Port already in use" errors, can't start application.

**Solutions**:
```bash
# 1. Find process using port
# Windows:
netstat -ano | findstr :8000
taskkill /PID <process_id> /F

# macOS/Linux:
lsof -i :8000
kill -9 <process_id>

# 2. Use alternative port
uvicorn main:app --port 8001

# 3. Update application configuration
export PORT=8001
python main.py
```

## Deployment Issues

### Issue: Docker Build Failures
**Symptoms**: Docker build process fails, dependency installation errors.

**Solutions**:
```bash
# 1. Clear Docker cache
docker builder prune
docker system prune -a

# 2. Build with verbose output
docker build --no-cache --progress=plain -t astro-ratan .

# 3. Check base image and dependencies
# Update Dockerfile:
FROM python:3.12-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc g++ \
    && rm -rf /var/lib/apt/lists/*

# 4. Use multi-stage builds for optimization
FROM python:3.12-slim as builder
COPY requirements.txt .
RUN pip wheel --no-cache-dir --no-deps --wheel-dir /wheels -r requirements.txt

FROM python:3.12-slim
COPY --from=builder /wheels /wheels
RUN pip install --no-cache /wheels/*
```

### Issue: Container Health Check Failures
**Symptoms**: Container marked as unhealthy, deployment rollbacks.

**Solutions**:
```bash
# 1. Test health endpoint manually
curl -f http://localhost:8000/health

# 2. Check health check configuration
# In Dockerfile:
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# 3. Debug health check inside container
docker exec -it container_name curl -f http://localhost:8000/health

# 4. Check application logs
docker logs container_name
```

## Debugging Tools and Techniques

### Application Logging
```python
# 1. Structured logging setup
import logging
import json

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_entry = {
            "timestamp": self.formatTime(record),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName
        }
        return json.dumps(log_entry)

# 2. Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ]
)

# 3. Add contextual logging
import contextvars
request_id = contextvars.ContextVar('request_id')

def log_with_context(message: str, level: str = "info"):
    rid = request_id.get(None)
    log_message = f"[{rid}] {message}" if rid else message
    getattr(logging, level)(log_message)
```

### Performance Profiling
```python
# 1. Profile function execution
import cProfile
import pstats

def profile_function(func):
    pr = cProfile.Profile()
    pr.enable()
    result = func()
    pr.disable()
    
    stats = pstats.Stats(pr)
    stats.sort_stats('cumulative')
    stats.print_stats(10)  # Top 10 functions
    
    return result

# 2. Memory profiling
from memory_profiler import profile

@profile
def memory_intensive_function():
    # Function implementation
    pass

# 3. Async profiling
import asyncio
import time

async def profile_async_function():
    start = time.perf_counter()
    result = await some_async_operation()
    end = time.perf_counter()
    print(f"Operation took {end - start:.4f} seconds")
    return result
```

## Emergency Procedures

### Service Recovery
```bash
# 1. Quick service restart
docker-compose restart app

# 2. Database connection recovery
python -c "
from app.services.supabase.client import get_supabase_client
client = get_supabase_client()
print('Database connection restored')
"

# 3. Cache flush for corrupted data
redis-cli FLUSHALL

# 4. Rollback to previous version
git checkout main
docker-compose up -d
```

### Incident Response Checklist
1. **Identify Impact**: How many users affected?
2. **Check Logs**: Review application and system logs
3. **Verify External Services**: Database, Redis, OpenAI, Astro Engine
4. **Quick Fix**: Apply immediate workaround if possible
5. **Monitor**: Verify resolution and monitor for recurrence
6. **Post-mortem**: Document issue and prevention measures

This troubleshooting guide covers the most common issues encountered in the Astro Ratan application and provides practical solutions for rapid problem resolution.
