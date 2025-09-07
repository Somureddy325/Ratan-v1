# API Keys vs JWT: Which is Better for Ratan-v1?

**Analysis Date**: September 4, 2025  
**Context**: User authentication strategy for astrology platform

---

## 🎯 **The Answer: Use BOTH (Hybrid Approach)**

Based on your Ratan-v1 architecture, here's the optimal strategy:

### **API Keys** = Service-to-Service Authentication
### **JWT Tokens** = User Authentication

---

## 🏗️ **Your Current Architecture Analysis**

You already have both systems implemented:

### ✅ **JWT System** (Already Built)
```python
# File: app/utils/jwt_handler.py
create_jwt_token(user_id)       # Create user tokens
verify_jwt_token(token)         # Validate user tokens
extract_user_id_from_token()    # Get user from token
```

### ✅ **API Key System** (Just Added)
```python
# File: app/core/security.py
verify_api_key(request, api_key)  # Validate service access
```

---

## 🎨 **Recommended Authentication Flow**

### **Two-Layer Security Model**

```mermaid
graph TD
    A[Mobile App/Website] -->|1. API Key| B[API Gateway]
    B -->|2. JWT Token| C[User Endpoints]
    B -->|API Key Only| D[Public Endpoints]
    
    C --> E[Personal Charts]
    C --> F[User Interpretations] 
    D --> G[Health Check]
    D --> H[Public Info]
```

### **Implementation Strategy**

#### **Layer 1: API Key** (Service Authentication)
```python
# Every request needs valid API key
headers = {
    "X-API-Key": "ratan_mobile_app_v1_abc123"
}
```

#### **Layer 2: JWT Token** (User Authentication)  
```python
# User-specific requests also need JWT
headers = {
    "X-API-Key": "ratan_mobile_app_v1_abc123",
    "Authorization": "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

---

## 🔄 **Complete User Journey**

### **Step 1: App Registration** (One-time)
```python
# Your mobile app gets API key
API_KEY = "ratan_mobile_v1_secure_key_2025"
```

### **Step 2: User Login** (Per user)
```python
# User logs in → receives JWT token
POST /auth/login
{
    "email": "user@example.com",
    "password": "password"
}
# Headers: X-API-Key: ratan_mobile_v1_secure_key_2025

# Response:
{
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "user_id": "user-uuid-here"
}
```

### **Step 3: Every Request** (Normal usage)
```python
# Get user's natal chart
GET /api/charts/natal
Headers:
  X-API-Key: ratan_mobile_v1_secure_key_2025      # Who's calling
  Authorization: Bearer eyJhbGciOiJIUzI1NiIs...   # Which user
```

---

## 🔍 **Detailed Comparison**

### **API Keys: For Service Identity**

#### ✅ **Pros**
- **Simple**: Just a string to validate
- **Persistent**: Never expires (until rotated)
- **Service-level**: Identifies which app/service
- **Rate limiting**: Per application limits

#### ❌ **Cons**
- **No user info**: Doesn't know which user
- **All-or-nothing**: Can't have user-specific permissions
- **Hard to revoke**: Affects entire application

#### **Perfect For**
```python
# Service identification
"Which mobile app is calling?" → API Key answers
"Which website integration?" → API Key answers
"Rate limiting per service" → API Key enables
```

---

### **JWT Tokens: For User Identity**

#### ✅ **Pros**
- **User-specific**: Contains user_id, permissions
- **Expiring**: Automatic security (expires in hours)
- **Stateless**: No database lookup needed
- **Rich data**: Can contain user permissions, roles

#### ❌ **Cons**
- **Expires**: User needs to refresh/login again
- **Larger size**: More data to send
- **Complex**: Requires proper validation

#### **Perfect For**
```python
# User identification  
"Which user wants their chart?" → JWT answers
"What permissions does user have?" → JWT contains
"Session management" → JWT handles expiration
```

---

## 🛠️ **Implementation for Ratan-v1**

### **Updated Security Function**
```python
# File: app/core/security.py

async def verify_request_auth(
    request: Request, 
    api_key: Optional[str] = None,
    require_user: bool = False
) -> Dict[str, Any]:
    """
    Two-layer authentication:
    1. API Key (required for all requests)
    2. JWT Token (required for user-specific endpoints)
    """
    # Layer 1: API Key validation
    if not await verify_api_key(request, api_key):
        raise HTTPException(401, "Invalid API key")
    
    auth_result = {"api_key_valid": True}
    
    # Layer 2: JWT validation (if required)
    if require_user:
        token = request.headers.get("Authorization", "").replace("Bearer ", "")
        if not token:
            raise HTTPException(401, "JWT token required")
            
        try:
            payload = verify_jwt_token(token)
            auth_result["user_id"] = payload["user_id"]
            auth_result["user_permissions"] = payload.get("permissions", [])
        except Exception as e:
            raise HTTPException(401, f"Invalid JWT token: {e}")
    
    return auth_result
```

### **Route Implementations**

#### **Public Endpoints** (API Key Only)
```python
@app.get("/health")
async def health_check(request: Request, api_key: str = Depends(api_key_header)):
    """Public endpoint - API key only"""
    await verify_request_auth(request, api_key, require_user=False)
    return {"status": "healthy"}

@app.get("/api/interpreters")  
async def list_interpreters(request: Request, api_key: str = Depends(api_key_header)):
    """Public endpoint - API key only"""
    await verify_request_auth(request, api_key, require_user=False)
    return {"interpreters": ["natal", "d9", "d10", "transit"]}
```

#### **User Endpoints** (API Key + JWT)
```python
@app.get("/api/charts/natal")
async def get_natal_chart(request: Request, api_key: str = Depends(api_key_header)):
    """User endpoint - requires both API key and JWT"""
    auth = await verify_request_auth(request, api_key, require_user=True)
    user_id = auth["user_id"]
    
    # Get user's personal natal chart
    chart = await get_user_natal_chart(user_id)
    return chart

@app.post("/api/interpretations")
async def create_interpretation(request: Request, api_key: str = Depends(api_key_header)):
    """User endpoint - requires both API key and JWT"""
    auth = await verify_request_auth(request, api_key, require_user=True)
    user_id = auth["user_id"]
    
    # Create interpretation for this specific user
    interpretation = await create_user_interpretation(user_id, request.json())
    return interpretation
```

---

## 📱 **Client-Side Implementation**

### **Mobile App Flow**
```typescript
// 1. App startup - configure API key
const API_KEY = "ratan_mobile_v1_secure_key_2025";

// 2. User login
async function login(email: string, password: string) {
    const response = await fetch('/auth/login', {
        method: 'POST',
        headers: {
            'X-API-Key': API_KEY,
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ email, password })
    });
    
    const { access_token, user_id } = await response.json();
    
    // Store JWT token locally
    localStorage.setItem('jwt_token', access_token);
    localStorage.setItem('user_id', user_id);
}

// 3. Make authenticated requests
async function getNatalChart() {
    const jwt_token = localStorage.getItem('jwt_token');
    
    const response = await fetch('/api/charts/natal', {
        headers: {
            'X-API-Key': API_KEY,           // Service identity
            'Authorization': `Bearer ${jwt_token}`  // User identity
        }
    });
    
    return await response.json();
}
```

### **Website Dashboard Flow**
```javascript
// Different API key for web dashboard
const API_KEY = "ratan_web_dashboard_v1_xyz789";

// Same JWT flow for user authentication
async function makeAuthenticatedRequest(endpoint) {
    return fetch(endpoint, {
        headers: {
            'X-API-Key': API_KEY,
            'Authorization': `Bearer ${getUserJWT()}`
        }
    });
}
```

---

## 🎯 **Why This Hybrid Approach is Perfect**

### **For Your Astrology Platform**

#### **API Keys Answer**: "Which app is calling?"
- `ratan_mobile_ios_v1` → iOS app
- `ratan_web_dashboard_v1` → Web interface  
- `ratan_partner_astroworld` → Partner integration
- Each gets different rate limits and permissions

#### **JWT Tokens Answer**: "Which user wants what?"
- User A requests their D9 chart
- User B requests transit analysis
- User C uploads birth data
- Each user sees only their own data

### **Security Benefits**
```python
# API Key compromised → Revoke one application access
# JWT Token compromised → Only affects one user session

# Perfect granular control:
# Block misbehaving app → Change API key
# User session expires → JWT handles automatically
# User logs out → JWT token becomes invalid
```

---

## 🚀 **Implementation Timeline**

### **Phase 1: Current (Development)**
```python
ENVIRONMENT=development
# Both API key and JWT return True → Easy testing
```

### **Phase 2: Enhanced Development**
```python
# Add JWT-based user endpoints
@app.get("/api/user/charts")  # Requires JWT
@app.get("/api/public/health")  # Only API key
```

### **Phase 3: Production Ready**
```python
ENVIRONMENT=production
API_KEY=ratan_prod_secure_key_2025
# Full two-layer authentication active
```

---

## 📋 **Final Recommendation**

### ✅ **Use BOTH - Here's Why:**

1. **API Keys** = Perfect for service/app identification
2. **JWT Tokens** = Perfect for user sessions
3. **You already have both systems built**
4. **Industry standard approach** (used by Stripe, GitHub, etc.)
5. **Scales perfectly** as you add mobile apps, web dashboards, partner integrations

### **Simple Rule**:
- **Every request** → Needs API key
- **User-specific requests** → Also needs JWT token

This gives you the **security of enterprise systems** with the **simplicity of your current development workflow**!

Would you like me to implement the hybrid authentication system for your specific endpoints?
