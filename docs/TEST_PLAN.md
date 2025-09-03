# Test Plan - Astro Ratan WebSocket & Authentication Testing

## 1. Manual WebSocket Test Cases

### Test Environment Setup
```bash
# Local environment requirements
Python 3.12+
FastAPI application running on localhost:8000
Local PostgreSQL on port 5432
Local Redis on port 6379
Mock services for Astro Engine and OpenAI
```

### TC-001: Basic WebSocket Connection (Current State)
**Objective**: Validate existing WebSocket functionality without authentication
**Prerequisites**: Application running without auth requirements

```python
# Test script: tests/manual/test_websocket_basic.py
import asyncio
import websockets
import json

async def test_basic_connection():
    uri = "ws://localhost:8000/api/ws/assistant/test-user-123"
    
    async with websockets.connect(uri) as websocket:
        # Test case 1: Valid question field
        test_message = {"question": "What is my career outlook?"}
        await websocket.send(json.dumps(test_message))
        
        response = await websocket.recv()
        response_data = json.loads(response)
        
        assert "data" in response_data
        assert "reply" in response_data["data"]
        print("✅ Basic connection test passed")

# Expected Result: Successful connection and astrological response
# Transit chart computed fresh (1 per session as per requirements)
```

### TC-002: Message Format Validation (Fallback Logic)
**Objective**: Verify message_handler.py:31-34 fallback from "question" to "message"

```python
async def test_message_fallback():
    uri = "ws://localhost:8000/api/ws/assistant/test-user-456"
    
    async with websockets.connect(uri) as websocket:
        # Test case 2a: Question field
        await websocket.send(json.dumps({"question": "Tell me about love"}))
        response1 = await websocket.recv()
        
        # Test case 2b: Message field (fallback)
        await websocket.send(json.dumps({"message": "What about finances?"}))
        response2 = await websocket.recv()
        
        # Test case 2c: Neither field (should error)
        await websocket.send(json.dumps({"invalid": "data"}))
        response3 = await websocket.recv()
        
        assert "reply" in json.loads(response1)["data"]
        assert "reply" in json.loads(response2)["data"]
        assert "error" in json.loads(response3)
        print("✅ Message fallback test passed")

# Expected Result: Both question and message fields work, invalid data errors
```

### TC-003: Concurrent Connections (Singleton Stress Test)
**Objective**: Test singleton pattern under load before Redis migration

```python
async def test_concurrent_connections():
    connections = []
    user_count = 50  # Start with 50, scale to 100
    
    try:
        # Connect 50 users simultaneously
        for i in range(user_count):
            uri = f"ws://localhost:8000/api/ws/assistant/user-{i}"
            websocket = await websockets.connect(uri)
            connections.append(websocket)
        
        # Send messages from all connections
        tasks = []
        for i, ws in enumerate(connections):
            message = {"question": f"User {i} career question"}
            tasks.append(ws.send(json.dumps(message)))
        
        await asyncio.gather(*tasks)
        
        # Receive responses
        responses = []
        for ws in connections:
            response = await ws.recv()
            responses.append(json.loads(response))
        
        # Validate all responses received
        assert len(responses) == user_count
        print(f"✅ {user_count} concurrent connections test passed")
        
    finally:
        # Cleanup connections
        for ws in connections:
            await ws.close()

# Expected Result: All connections succeed, responses received
# Note: May reveal singleton thread safety issues
```

### TC-004: JWT Authentication (Post-Implementation)
**Objective**: Test JWT token validation for WebSocket connections

```python
import jwt
from datetime import datetime, timedelta

def generate_mock_jwt(user_id: str) -> str:
    """Generate mock JWT for testing"""
    payload = {
        "user_id": user_id,
        "exp": datetime.utcnow() + timedelta(hours=1),
        "iat": datetime.utcnow()
    }
    return jwt.encode(payload, "test-secret", algorithm="HS256")

async def test_jwt_authentication():
    # Test case 4a: Valid JWT token
    valid_token = generate_mock_jwt("test-user-789")
    uri = f"ws://localhost:8000/api/ws/assistant/test-user-789?token={valid_token}"
    
    async with websockets.connect(uri) as websocket:
        await websocket.send(json.dumps({"question": "Test with valid token"}))
        response = await websocket.recv()
        assert "reply" in json.loads(response)["data"]
    
    # Test case 4b: Invalid JWT token
    invalid_token = "invalid.jwt.token"
    uri = f"ws://localhost:8000/api/ws/assistant/test-user-789?token={invalid_token}"
    
    try:
        async with websockets.connect(uri) as websocket:
            # Should not reach here
            assert False, "Connection should have been rejected"
    except websockets.exceptions.ConnectionClosedError as e:
        assert e.code == 4001  # Unauthorized
        print("✅ Invalid token correctly rejected")

# Expected Result: Valid tokens allow connection, invalid tokens rejected with 4001
```

### TC-005: Input Validation (Pydantic Integration)
**Objective**: Test Pydantic validation without breaking existing functionality

```python
async def test_input_validation():
    uri = "ws://localhost:8000/api/ws/assistant/validation-test"
    
    async with websockets.connect(uri) as websocket:
        # Test case 5a: Valid message within limits
        valid_msg = {"question": "What does my birth chart say?" * 10}  # ~300 chars
        await websocket.send(json.dumps(valid_msg))
        response = await websocket.recv()
        assert "reply" in json.loads(response)["data"]
        
        # Test case 5b: Message too long (>2000 chars)
        long_msg = {"question": "x" * 2500}
        await websocket.send(json.dumps(long_msg))
        response = await websocket.recv()
        assert "error" in json.loads(response)
        
        # Test case 5c: Empty message
        empty_msg = {"question": "", "message": ""}
        await websocket.send(json.dumps(empty_msg))
        response = await websocket.recv()
        assert "error" in json.loads(response)
        
        print("✅ Input validation test passed")

# Expected Result: Valid messages pass, invalid messages return structured errors
```

## 2. OTPLess Integration Testing

### TC-006: OTP Send/Verify Flow
**Objective**: Test existing OTPLess functionality and JWT extension

```python
import httpx

async def test_otpless_flow():
    base_url = "http://localhost:8000/api/auth"
    
    # Test case 6a: Send OTP
    send_payload = {"phone_number": "+1234567890"}
    
    async with httpx.AsyncClient() as client:
        response = await client.post(f"{base_url}/send-otp", json=send_payload)
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert "order_id" in data
        order_id = data["order_id"]
        
        # Test case 6b: Verify OTP (mock)
        verify_payload = {
            "phone_number": "+1234567890",
            "otp": "1234",  # Mock OTP
            "order_id": order_id
        }
        
        response = await client.post(f"{base_url}/verify-otp", json=verify_payload)
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        
        # Test case 6c: JWT issuance (post-implementation)
        if "jwt_token" in data:
            jwt_token = data["jwt_token"]
            # Validate JWT format
            import jwt
            decoded = jwt.decode(jwt_token, options={"verify_signature": False})
            assert "user_id" in decoded
            assert "exp" in decoded
            print("✅ JWT issuance test passed")

# Expected Result: OTPLess flow works, JWT issued post-verification
```

## 3. Redis Connection Management Testing

### TC-007: Redis WebSocket Storage (Post-Singleton Migration)
**Objective**: Validate Redis-backed connection management

```python
import redis
import json
import time

async def test_redis_connection_storage():
    # Setup Redis client
    redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
    
    # Test case 7a: Store connection metadata
    user_id = "redis-test-user"
    connection_data = {
        "connection_id": f"{user_id}_12345",
        "connected_at": time.time(),
        "process_id": 12345
    }
    
    # Store in Redis (HSET pattern as specified)
    redis_client.hset("ws_connections", user_id, json.dumps(connection_data))
    redis_client.expire("ws_connections", 1800)  # 30min TTL
    
    # Test case 7b: Retrieve connection data
    stored_data = redis_client.hget("ws_connections", user_id)
    retrieved = json.loads(stored_data)
    
    assert retrieved["connection_id"] == connection_data["connection_id"]
    assert retrieved["process_id"] == connection_data["process_id"]
    
    # Test case 7c: TTL validation
    ttl = redis_client.ttl("ws_connections")
    assert 1700 < ttl <= 1800  # Approximately 30min
    
    print("✅ Redis connection storage test passed")

# Expected Result: Connection metadata stored/retrieved successfully with TTL
```

## 4. Load Testing with Artillery

### Artillery Configuration (load-test.yml)
```yaml
config:
  target: 'http://localhost:8000'
  phases:
    # Week 1: Start with 100 users
    - duration: 60
      arrivalRate: 1.67  # 100 users over 60 seconds
    # Week 2: Scale to 10k users (for future)
    # - duration: 60
    #   arrivalRate: 167  # 10k users over 60 seconds
  defaults:
    headers:
      Content-Type: 'application/json'

scenarios:
  - name: "WebSocket Connection and Message"
    weight: 100
    engine: ws
    flow:
      - connect:
          url: "/api/ws/assistant/load-test-user-{{ $randomString() }}"
      - send:
          payload: 
            question: "What is my career outlook in the coming year?"
      - think: 2
      - receive
      - disconnect

# Performance Targets:
# - Latency: <100ms for local testing
# - Error Rate: <1%
# - Throughput: 100 concurrent connections (Week 1)
# - Memory Usage: Monitor connection_manager singleton performance
```

### TC-008: Artillery Load Test Execution
```bash
# Install Artillery
npm install -g artillery

# Run Week 1 load test
artillery run load-test.yml

# Expected Metrics:
# - Average latency < 100ms
# - 95th percentile < 200ms
# - Error rate < 1%
# - Successful WebSocket connections: ~100
# - Transit chart computations: ~100 (1 per session)

# Monitor application during test:
# - Memory usage (singleton connection storage)
# - Database connection pool utilization (max 4)
# - Redis cache hit rates
# - OpenAI API call volume (500-token limit)
```

## 5. Mock Service Setup

### Mock Astro Engine
```python
# mock_services/astro_engine.py
from flask import Flask, request, jsonify
import json

app = Flask(__name__)

@app.route('/api/generate-chart', methods=['POST'])
def generate_chart():
    """Mock Astro Engine returning ~2.3MB chart data"""
    
    # Sample chart data structure (scaled to ~2.3MB)
    chart_data = {
        "chart_type": "natal",
        "planetary_positions": {"sun": "aries_15_30"} * 1000,  # Repeated data
        "houses": {"house_1": "detailed_house_data"} * 1000,
        "aspects": {"sun_moon": "conjunction_data"} * 1000,
        "raw_data": "x" * 1000000  # Padding to reach ~2.3MB
    }
    
    return jsonify(chart_data)

@app.route('/health', methods=['GET'])
def health():
    return {"status": "healthy"}

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)
```

### Mock OpenAI API
```python
# mock_services/openai_api.py
from flask import Flask, request, jsonify

app = Flask(__name__)

@app.route('/v1/chat/completions', methods=['POST'])
def chat_completions():
    """Mock OpenAI returning 500-token responses"""
    
    # Generate ~500 token response (approximately 375 words)
    astrological_response = """
    Based on your birth chart analysis, I can see several significant planetary influences 
    that will shape your career path in the coming months. Your natal Sun in the 10th 
    house of career and reputation indicates a natural leadership ability and strong 
    professional ambitions. The current transit of Jupiter through your 6th house of 
    daily work suggests that opportunities for career advancement will come through 
    dedicated service and attention to detail in your current role.
    
    The upcoming Mars conjunction to your Midheaven in three months will bring a surge 
    of professional energy and the potential for a significant career breakthrough. This 
    is an excellent time to take initiative on important projects and assert your 
    leadership capabilities. However, be mindful of the Mercury retrograde period 
    affecting your 2nd house of income, which may cause temporary delays in salary 
    negotiations or contract discussions.
    
    Your North Node placement suggests that your soul's purpose involves developing 
    skills in communication and sharing your knowledge with others. Consider opportunities 
    that allow you to teach, mentor, or guide others in your field. The supportive 
    trine between Venus and your natal Saturn indicates that perseverance and patience 
    in professional relationships will yield long-term benefits and recognition.
    """ * 2  # Duplicate to reach ~500 tokens
    
    response = {
        "choices": [{
            "message": {
                "content": astrological_response,
                "role": "assistant"
            },
            "finish_reason": "stop"
        }],
        "usage": {
            "prompt_tokens": 100,
            "completion_tokens": 500,
            "total_tokens": 600
        }
    }
    
    return jsonify(response)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5002)
```

## 6. Environment Configuration

### .env file for testing
```bash
# Database (local for testing, remove hardcoded from client.py:29-32)
DB_HOST=localhost
DB_PORT=5432
DB_NAME=astro_ratan_test
DB_USER=postgres
DB_PASSWORD=test_password

# Redis
REDIS_URL=redis://localhost:6379/0
CACHE_TTL_TRANSIT=3600

# OTPLess (mock/test credentials)
CLIENT_ID_OTP=test_client_id
CLIENT_SECRET_OTP=test_client_secret
APP_ID_OTP=test_app_id

# OpenAI (mock API)
OPENAI_API_KEY=mock_api_key
OPENAI_MODEL=gpt-4o-mini
OPENAI_BASE_URL=http://localhost:5002/v1  # Point to mock service
MAX_CHART_TOKENS=500

# Astro Engine (mock API)
ASTRO_ENGINE_URL=http://localhost:5001/api
ASTRO_ENGINE_API_KEY=mock_astro_key

# Testing flags
REQUIRE_WS_AUTH=false  # Start with auth disabled for baseline testing
DEBUG=true
LOG_LEVEL=DEBUG
```

## 7. Test Execution Schedule

### Week 1 Daily Testing
```
Day 1-2: Environment Setup
- [ ] Local PostgreSQL/Redis installation
- [ ] Mock services deployment
- [ ] Basic connectivity tests

Day 3-4: Baseline Testing  
- [ ] TC-001: Basic WebSocket connection
- [ ] TC-002: Message fallback logic
- [ ] TC-006: OTPLess flow (existing)

Day 5-6: Stress Testing
- [ ] TC-003: Concurrent connections (50-100 users)
- [ ] TC-008: Artillery load test baseline
- [ ] Performance metrics collection

Day 7: Pre-Implementation Validation
- [ ] All manual tests passing
- [ ] Mock services stable
- [ ] Performance baseline established
```

### Week 2 Implementation Testing
```
Phase 1: Authentication
- [ ] TC-004: JWT validation
- [ ] TC-006: OTPLess JWT extension

Phase 2: Validation
- [ ] TC-005: Pydantic input validation
- [ ] Regression testing for message fallback

Phase 3: Redis Migration
- [ ] TC-007: Redis connection storage
- [ ] Migration testing with connection preservation

Phase 4: Load Testing
- [ ] Artillery scale-up to 10k users
- [ ] Performance validation under load
```

## 8. Success Criteria

### Functional Testing
- [ ] All WebSocket connections succeed with proper authentication
- [ ] Message fallback logic preserved (question → message)
- [ ] OTPLess integration with JWT issuance working
- [ ] Input validation rejecting invalid data without breaking valid flows
- [ ] Redis connection management replacing singleton pattern

### Performance Testing
- [ ] 100 concurrent WebSocket connections (Week 1)
- [ ] <100ms average response latency (local environment)
- [ ] <1% error rate under load
- [ ] Memory usage stable during singleton → Redis migration
- [ ] Database connection pool (max 4) not exceeded

### Integration Testing
- [ ] Mock Astro Engine returning ~2.3MB responses
- [ ] Mock OpenAI respecting 500-token limit
- [ ] Transit chart computation (1 per session) validated
- [ ] Chart data flow: bootstrap.py → interpreters → OpenAI preserved

## 9. Risk Mitigation Testing

### Breaking Change Validation
- [ ] Backward compatibility with existing message formats
- [ ] Graceful error handling for invalid tokens/data
- [ ] Connection recovery after Redis failures
- [ ] Fallback to in-memory storage if Redis unavailable

### Security Testing
- [ ] JWT token validation (valid/invalid/expired scenarios)
- [ ] Input sanitization (XSS, injection prevention)
- [ ] Connection limits (prevent resource exhaustion)
- [ ] Error message sanitization (no sensitive data exposure)

---

**Test Plan Status**: Ready for execution
**Dependencies**: Local environment setup, mock services deployment
**Timeline**: 7 days for Week 1 baseline testing, additional 7 days for Week 2 implementation testing
