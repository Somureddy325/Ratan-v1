# API Keys: Complete Guide (Beginner to Advanced)

**Context**: Understanding API Keys in the Ratan-v1 Astrology Platform

---

## 🌟 **Beginner Level: What is an API Key?**

### **Simple Definition**
An API key is like a **digital password** that identifies who is making requests to your web service.

### **Real-World Analogy**
Think of an API key like:
- **Hotel Key Card**: Only guests with valid cards can access their rooms
- **Library Card**: Only cardholders can borrow books
- **VIP Pass**: Only VIP members can access exclusive areas

### **In Your Ratan-v1 Platform**
```
🌐 Frontend App → [API Key: "abc123"] → 🔒 Your API → 📊 Astrology Data
```

**Example Request**:
```bash
curl -H "X-API-Key: abc123" http://localhost:8000/api/charts/natal
```

---

## 🔧 **Intermediate Level: How API Keys Work**

### **Basic Authentication Flow**

```mermaid
graph TD
    A[Client/App] -->|Request + API Key| B[Your API Server]
    B -->|Validate Key| C{Key Valid?}
    C -->|Yes| D[Process Request]
    C -->|No| E[Return 401 Unauthorized]
    D --> F[Return Data]
```

### **Types of API Keys**

#### 1. **Simple String Keys** (Current in Ratan-v1)
```python
# Environment variable
API_KEY = "ratan-astro-2025-secure-key-xyz789"

# Usage in your code
if request_api_key == API_KEY:
    return True  # Valid
```

#### 2. **Generated Random Keys**
```python
import secrets

# Generate secure random key
api_key = secrets.token_urlsafe(32)
# Result: "A8wX9pQ2rN5sT7uZ1mK4cF6hB3jL0vE9"
```

#### 3. **JWT-Based Keys** (Advanced)
```python
# Self-contained token with metadata
jwt_key = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
# Contains: user_id, permissions, expiration
```

### **Where API Keys Are Sent**

#### **HTTP Header** (Recommended)
```bash
curl -H "X-API-Key: your-key-here" http://localhost:8000/api/charts
```

#### **Query Parameter** (Less Secure)
```bash
curl "http://localhost:8000/api/charts?api_key=your-key-here"
```

#### **Bearer Token** (OAuth Style)
```bash
curl -H "Authorization: Bearer your-key-here" http://localhost:8000/api/charts
```

---

## 🚀 **Advanced Level: Production API Key Systems**

### **Enterprise API Key Architecture**

```python
# Advanced API Key Model (Database-backed)
class APIKey:
    id: UUID
    key_hash: str           # SHA-256 hash (never store plaintext)
    user_id: str
    name: str               # "Mobile App", "Dashboard", etc.
    permissions: List[str]  # ["read:charts", "write:interpretations"]
    rate_limit: int         # Requests per minute
    created_at: datetime
    last_used: datetime
    is_active: bool
    expires_at: datetime    # Optional expiration
```

### **Security Best Practices**

#### 1. **Never Store Plaintext Keys**
```python
import hashlib

def hash_api_key(key: str) -> str:
    """Store hashed version, not the actual key"""
    return hashlib.sha256(key.encode()).hexdigest()

# Store: "a665a45920422f9d417e4867efdc4fb8a04a1f3fff1fa07e998e86f7f7a27ae3"
# Never: "my-secret-key"
```

#### 2. **Key Rotation Strategy**
```python
class APIKeyManager:
    async def rotate_key(self, old_key: str) -> str:
        """Generate new key, disable old one after grace period"""
        new_key = secrets.token_urlsafe(32)
        await self.schedule_key_deprecation(old_key, days=30)
        return new_key
```

#### 3. **Rate Limiting Implementation**
```python
# Redis-based rate limiting
async def check_rate_limit(api_key: str) -> bool:
    key = f"rate_limit:{api_key}"
    current = await redis.get(key)
    
    if current is None:
        await redis.setex(key, 60, 1)  # 1 request in 60 seconds
        return True
    
    if int(current) >= 100:  # 100 requests per minute
        return False
    
    await redis.incr(key)
    return True
```

---

## 🔒 **Security Considerations**

### **Common Vulnerabilities**

#### 1. **Key Exposure in Logs**
```python
# ❌ WRONG - Logs the actual key
logger.info(f"API request with key: {api_key}")

# ✅ CORRECT - Log only hash or partial key
logger.info(f"API request with key: {api_key[:8]}...")
```

#### 2. **Key in URL Parameters**
```bash
# ❌ VULNERABLE - Key appears in server logs, browser history
GET /api/charts?api_key=secret123

# ✅ SECURE - Key in header (not logged by default)
GET /api/charts
X-API-Key: secret123
```

#### 3. **No Rate Limiting**
```python
# ❌ VULNERABLE - Allows unlimited requests
async def verify_api_key(key: str) -> bool:
    return key == VALID_KEY

# ✅ SECURE - Rate limited
async def verify_api_key(key: str) -> bool:
    if not await check_rate_limit(key):
        raise HTTPException(429, "Rate limit exceeded")
    return key == VALID_KEY
```

---

## 🏗️ **Implementation in Ratan-v1 Platform**

### **Current Implementation (Development)**
```python
# File: app/core/security.py
async def verify_api_key(request: Request, api_key: Optional[str] = None) -> bool:
    environment = os.getenv("ENVIRONMENT", "development")
    
    if environment == "development":
        return True  # No API key required for dev
    
    if environment == "production":
        production_key = os.getenv("API_KEY")
        request_key = api_key or request.headers.get("X-API-Key")
        return request_key == production_key
```

### **Environment Configuration**
```bash
# .env file
ENVIRONMENT=development     # development|production|staging
API_KEY=ratan-astro-secure-2025-xyz789  # Only used in production
```

### **Usage in Routes**
```python
from app.core.security import verify_api_key

@app.get("/api/charts/natal")
async def get_natal_chart(
    request: Request,
    api_key: str = Depends(api_key_header)
):
    if not await verify_api_key(request, api_key):
        raise HTTPException(401, "Invalid API key")
    
    # Process astrology chart request
    return {"chart": "natal_data"}
```

---

## 🌍 **Real-World Examples**

### **Popular API Key Patterns**

#### 1. **OpenAI Style** (Prefixed)
```
sk-proj-abc123...  # "sk" = secret key, "proj" = project
```

#### 2. **GitHub Style** (Personal Access Token)
```
ghp_abc123...      # "ghp" = GitHub personal
```

#### 3. **AWS Style** (Access Key + Secret)
```
Access Key: AKIAIOSFODNN7EXAMPLE
Secret Key: wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
```

#### 4. **Stripe Style** (Environment Prefixed)
```
pk_test_abc123...  # Publishable key (test)
sk_live_xyz789...  # Secret key (live)
```

### **Your Astrology Platform Use Cases**

#### 1. **Mobile App Integration**
```python
# Mobile app requests natal chart
headers = {"X-API-Key": "ratan_mobile_v1_abc123"}
response = await client.post("/api/charts/natal", 
                           json=birth_data, 
                           headers=headers)
```

#### 2. **Partner Integration**
```python
# Astrology website using your API
headers = {"X-API-Key": "partner_astroworld_xyz789"}
response = await client.get("/api/interpreters/d9", headers=headers)
```

#### 3. **Admin Dashboard**
```python
# Internal admin tools
headers = {"X-API-Key": "admin_dashboard_secure_key"}
response = await client.get("/api/admin/stats", headers=headers)
```

---

## 📊 **API Key Management Best Practices**

### **Development Phase (Current)**
```python
# Keep it simple for development
ENVIRONMENT=development  # No API key required
# Focus on building features, not security complexity
```

### **Staging Phase**
```python
# Test with real API keys
ENVIRONMENT=staging
API_KEY=staging_test_key_123
# Validate security works before production
```

### **Production Phase**
```python
# Strict security
ENVIRONMENT=production
API_KEY=prod_secure_key_xyz789_very_long_and_random
# Full logging, rate limiting, monitoring
```

### **Monitoring & Analytics**
```python
# Track API usage
{
    "api_key": "mobile_app_v1",
    "endpoint": "/api/charts/natal",
    "requests_today": 1247,
    "rate_limit_hits": 3,
    "last_used": "2025-09-04T10:30:00Z"
}
```

---

## 🎯 **Key Takeaways for Ratan-v1**

### **Current State** ✅
- **Development friendly**: No API key friction
- **Production ready**: Environment-based security
- **Scalable**: Easy to enhance when needed

### **Next Steps** (When Deploying)
1. **Generate secure production key**:
   ```python
   import secrets
   prod_key = f"ratan_prod_{secrets.token_urlsafe(32)}"
   ```

2. **Set production environment**:
   ```bash
   ENVIRONMENT=production
   API_KEY=ratan_prod_A8wX9pQ2rN5sT7uZ1mK4cF6hB3jL0vE9
   ```

3. **Add rate limiting** (when needed):
   ```python
   # 100 requests per minute per API key
   if not await check_rate_limit(api_key):
       raise HTTPException(429, "Rate limit exceeded")
   ```

### **Advanced Features** (Future)
- **Multiple API keys per user**
- **Permission-based access** (`read:charts`, `write:interpretations`)
- **Usage analytics and billing**
- **Automatic key rotation**

---

## 🔮 **API Keys in Astrology Context**

Your Ratan-v1 platform could have different API keys for different use cases:

```python
# Different keys for different chart types
"ratan_natal_charts_key"     # Only natal chart access
"ratan_transit_key"          # Only transit analysis
"ratan_full_access_key"      # All astrology features

# Different keys for different clients
"ratan_mobile_ios_key"       # iOS app
"ratan_web_dashboard_key"    # Web interface  
"ratan_partner_api_key"      # Third-party integrations
```

This gives you fine-grained control over who can access what parts of your astrology platform!

---

**Summary**: API keys start simple (like passwords) but can become sophisticated authentication systems. Your current implementation is perfect for development - easy to use now, secure when you need it later!
