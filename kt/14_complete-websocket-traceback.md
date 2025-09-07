# Complete WebSocket Flow Traceback Documentation

**Document Version**: 1.0  
**Created**: September 7, 2025  
**Purpose**: Complete end-to-end traceback of assistant_websocket route with every function, dependency, and data flow  
**Target Audience**: Development Team  

---

## 📋 Table of Contents

1. [Flow Overview](#flow-overview)
2. [Layer 1: WebSocket Route Entry Point](#layer-1-websocket-route-entry-point)
3. [Layer 2: Connection Management](#layer-2-connection-management)
4. [Layer 3: Message Handling](#layer-3-message-handling)
5. [Layer 4: Session Management](#layer-4-session-management)
6. [Layer 5: Chart Interpretation System](#layer-5-chart-interpretation-system)
7. [Layer 6: OpenAI Integration](#layer-6-openai-integration)
8. [Layer 7: Database Services](#layer-7-database-services)
9. [Layer 8: Caching & Performance](#layer-8-caching--performance)
10. [Flow Diagrams](#flow-diagrams)
11. [Function Dependencies Map](#function-dependencies-map)

---

## Flow Overview

```mermaid
graph TB
    A[WebSocket Request] --> B[JWT Authentication]
    B --> C[Connection Manager]
    C --> D[Message Handler]
    D --> E[Session Bootstrap]
    E --> F[Chart Interpreters]
    F --> G[OpenAI Assistant]
    G --> H[Database Storage]
    H --> I[Response Delivery]
```

---

## Layer 1: WebSocket Route Entry Point

### File: `app/api/routes/websockets.py`

#### Primary Function: `assistant_websocket()`

```python
@router.websocket("/ws/assistant/{user_id}")
async def assistant_websocket(
    websocket: WebSocket, 
    user_id: str,
    connection_manager: ConnectionManager = Depends(get_connection_manager)
):
```

**Function Flow:**
1. **Dependency Injection**: `get_connection_manager()` creates ConnectionManager instance
2. **Authentication**: Optional JWT verification
3. **Connection Establishment**: WebSocket accept and registration
4. **Message Loop**: Continuous message processing
5. **Error Handling**: Comprehensive exception management

#### Dependencies Called:

##### 1. `get_connection_manager()` - Factory Function
- **File**: `app/services/websocket/connection_manager.py`
- **Purpose**: Creates ConnectionManager instance
- **Returns**: ConnectionManager object

##### 2. `verify_websocket_auth()` - Authentication Dependency
- **File**: `app/api/dependencies.py`
- **Purpose**: JWT token validation
- **Returns**: Authentication result dict

##### 3. `connection_manager.connect()`
- **Purpose**: Register WebSocket connection
- **Parameters**: websocket, user_id
- **Side Effects**: Stores connection in Redis + local memory

##### 4. `message_handler.get_message_handler()`
- **Purpose**: Create message handler instance
- **Parameters**: connection_manager
- **Returns**: MessageHandler object

##### 5. Input Validation Functions:
- `WebSocketInputMessage.model_validate()` - Pydantic validation
- `create_validation_error_response()` - Error response formatting

#### Message Processing Loop Functions:

1. **`websocket.receive_json()`** - Receive raw JSON data
2. **Ping/Pong Handling** - Connection health checks
3. **`handler.handle_message()`** - Main message processing
4. **Error Response Functions** - Various error scenarios

---

## Layer 2: Connection Management

### File: `app/services/websocket/connection_manager.py`

#### Primary Class: `ConnectionManager`

##### Constructor: `__init__()`
```python
def __init__(self):
    self.local_connections: Dict[str, WebSocket] = {}
    self.user_conversations: Dict[str, str] = {}
    self.connection_metadata: weakref.WeakValueDictionary = weakref.WeakValueDictionary()
    self.memory_fallback: Dict[str, Dict[str, Any]] = {}
```

**Initializes:**
- Local connection storage
- Redis client (lazy initialization)
- Circuit breaker for Redis operations
- Memory fallback systems
- Performance tracking variables

#### Core Functions:

##### 1. `redis_client` Property (Lazy Initialization)
```python
@property
def redis_client(self) -> Optional[redis.Redis]:
```
**Dependencies:**
- `redis.Redis.from_url()` - Redis connection
- `settings.REDIS_URL` - Configuration
- Connection pooling parameters

##### 2. `connect()` Function
```python
async def connect(self, websocket: WebSocket, user_id: str) -> None:
```
**Step-by-step Flow:**
1. `websocket.accept()` - Accept WebSocket connection
2. Store in `self.local_connections[user_id] = websocket`
3. Create connection metadata dict
4. `_store_connection_in_redis()` - Persist to Redis
5. Update performance counters

**Dependencies:**
- `_store_connection_in_redis()` - Redis storage function
- `time.time()` - Timestamp generation
- `os.getpid()` - Process ID for metadata

##### 3. `_store_connection_in_redis()` Function
```python
@redis_circuit_breaker
def _store_connection_in_redis(self, user_id: str, connection_metadata: Dict[str, Any]) -> bool:
```
**Protected by Circuit Breaker**
**Steps:**
1. Check Redis client availability
2. Create Redis key: `{settings.WS_REDIS_KEY_PREFIX}:{user_id}`
3. `json.dumps(connection_metadata)` - Serialize metadata
4. `redis_client.hset()` - Store in Redis hash
5. `redis_client.expire()` - Set TTL
6. Fallback to memory if Redis fails

##### 4. `send_message()` Function
```python
async def send_message(self, user_id: str, message_type: str, data: Dict[str, Any]) -> None:
```
**Steps:**
1. Check `user_id in self.local_connections`
2. Format message: `{"type": message_type, "data": data}`
3. `websocket.send_json(message)` - Send to client
4. `_update_last_activity()` - Update Redis timestamp
5. Error handling and cleanup

##### 5. `disconnect()` Function
```python
def disconnect(self, user_id: str) -> None:
```
**Cleanup Steps:**
1. WebSocket state check and graceful close
2. `asyncio.create_task(websocket.close())` - Non-blocking close
3. Remove from `self.local_connections`
4. Remove from `self.user_conversations`
5. `_remove_connection_from_redis()` - Redis cleanup

##### 6. Additional Functions:
- `send_text()` - Send plain text messages
- `broadcast()` - Send to all connected clients
- `get_connection_stats()` - Performance metrics
- `cleanup_idle_connections()` - Maintenance function

---

## Layer 3: Message Handling

### File: `app/services/websocket/message_handler.py`

#### Primary Class: `MessageHandler`

##### Constructor:
```python
def __init__(self, connection_manager=None):
    self.connection_manager = connection_manager or get_connection_manager()
    self.active_tasks: Dict[str, asyncio.Task] = {}
```

#### Core Function: `handle_message()`

```python
async def handle_message(self, websocket: WebSocket, user_id: str, validated_data: WebSocketInputMessage) -> None:
```

**Complete Step-by-Step Flow:**

##### Step 1: Extract Message Data
```python
question = validated_data.question or validated_data.message
thread_id = validated_data.thread_id
conversation_id = validated_data.conversation_id
```

##### Step 2: Session Initialization
```python
session_data = await initialize_session(
    user_id=user_id,
    question=question,
    thread_id=thread_id,
    conversation_id=conversation_id
)
```

**Dependencies for initialize_session():**
- See Layer 4 detailed breakdown below

##### Step 3: Response Processing
```python
assistant_response = session_data.get("assistant_response")
response_thread_id = session_data.get("thread_id")
response_conversation_id = session_data.get("conversation_id")
```

##### Step 4: WebSocket Response
```python
await websocket.send_json({
    "type": "assistant_response",
    "data": {
        "reply": assistant_response,
        "thread_id": response_thread_id,
        "conversation_id": response_conversation_id
    }
})
```

##### Step 5: Conversation State Update
```python
if response_conversation_id:
    self.connection_manager.set_conversation(user_id, response_conversation_id)
```

#### Factory Function: `get_message_handler()`
```python
def get_message_handler(connection_manager=None) -> MessageHandler:
    return MessageHandler(connection_manager)
```

---

## Layer 4: Session Management

### File: `app/services/session/bootstrap.py`

#### Primary Function: `initialize_session()`

```python
async def initialize_session(
    user_id: str,
    question: str,
    thread_id: Optional[str] = None,
    conversation_id: Optional[str] = None
) -> dict:
```

**Complete Function Flow:**

##### Step 1: User Profile Retrieval
```python
supabase_client = await get_supabase_client()
```

**Sub-dependencies:**
- `get_supabase_client()` from `app/services/supabase/client.py`
- Database connection establishment
- Authentication token management

##### Step 2: Fetch User Data
```python
user_response = await supabase_client.table("users").select("*").eq("id", user_id).execute()
user_data = user_response.data[0] if user_response.data else None
```

##### Step 3: Chart Interpretations Retrieval
```python
interpretations_service = await InterpretedChartsService.create()
user_interpretations = await interpretations_service.get_user_interpretations(user_id)
```

**InterpretedChartsService Dependencies:**
- `get_supabase_client()` - Database connection
- SQL queries to `interpreted_charts` table
- Data serialization/deserialization

##### Step 4: Chart Type Processing
```python
required_charts = ["natal", "transit", "d9", "d10", "dasha", "astakavarga"]
missing_charts = []
existing_interpretations = {}

for chart_type in required_charts:
    existing = next((item for item in user_interpretations if item["chart_type"] == chart_type), None)
    if existing:
        existing_interpretations[chart_type] = existing["interpretation"]
    else:
        missing_charts.append(chart_type)
```

##### Step 5: Missing Chart Processing (Critical Section)

For each missing chart type, the system calls specific interpreter functions:

###### A. Chart Registry Lookup
```python
from app.services.mini_interpreters.chart_registry import get_interpreter

for chart_type in missing_charts:
    interpreter_class = get_interpreter(chart_type)
    interpreter = interpreter_class()
```

**get_interpreter() Function Dependencies:**
- `NatalMiniInterpreter` - Natal chart interpretation
- `TransitMiniInterpreter` - Transit chart interpretation  
- `D9MiniInterpreter` - Navamsa chart interpretation
- `D10MiniInterpreter` - Dasamsa chart interpretation
- `DashaMiniInterpreter` - Dasha period interpretation
- `AstakavargaMiniInterpreter` - Astakavarga interpretation

###### B. Individual Chart Interpretation Process

**For each interpreter, the following functions are called:**

##### Natal Chart Interpreter (`NatalMiniInterpreter`)
```python
class NatalMiniInterpreter(BaseMiniInterpreter):
    async def interpret(self, user_id: str) -> str:
```

**Internal Function Calls:**
1. `get_user_chart_data()` - Fetch raw chart data
2. `get_cached_interpretation()` - Check Redis cache
3. `format_natal_data()` - Data preprocessing
4. `call_openai_for_interpretation()` - LLM call
5. `cache_interpretation()` - Store in Redis
6. `store_in_database()` - Persist to DB

**OpenAI Integration Functions:**
- `compose_natal_prompt()` - Specialized prompt creation
- `OpenAI().chat.completions.create()` - LLM API call
- `parse_openai_response()` - Response processing
- `validate_interpretation()` - Quality checks

##### Transit Chart Interpreter (`TransitMiniInterpreter`)
```python
async def interpret(self, user_id: str) -> str:
```

**Additional Functions:**
1. `get_current_planetary_positions()` - Real-time data
2. `calculate_transit_aspects()` - Aspect calculations
3. `format_transit_data()` - Data structuring
4. `get_transit_significance()` - Impact analysis
5. `compose_transit_prompt()` - Specialized prompting
6. Same OpenAI integration as above

##### D9/Navamsa Interpreter (`D9MiniInterpreter`)
```python
async def interpret(self, user_id: str) -> str:
```

**Specialized Functions:**
1. `calculate_navamsa_positions()` - D9 calculations
2. `get_d9_strength_analysis()` - Planetary strength
3. `analyze_marriage_indicators()` - Relationship analysis
4. `format_d9_data()` - Data structuring
5. `compose_d9_prompt()` - Specialized prompting

##### D10/Dasamsa Interpreter (`D10MiniInterpreter`)
```python
async def interpret(self, user_id: str) -> str:
```

**Career-specific Functions:**
1. `calculate_dasamsa_positions()` - D10 calculations
2. `analyze_career_indicators()` - Professional analysis
3. `get_10th_house_analysis()` - Career house focus
4. `format_d10_data()` - Data structuring
5. `compose_d10_prompt()` - Career-focused prompting

##### Dasha Interpreter (`DashaMiniInterpreter`)
```python
async def interpret(self, user_id: str) -> str:
```

**Time-period Functions:**
1. `calculate_current_dasha()` - Current period calculation
2. `get_mahadasha_details()` - Major period analysis
3. `get_antardasha_details()` - Sub-period analysis
4. `get_pratyantardasha_details()` - Sub-sub period
5. `format_dasha_timeline()` - Timeline structuring
6. `compose_dasha_prompt()` - Time-focused prompting

##### Astakavarga Interpreter (`AstakavargaMiniInterpreter`)
```python
async def interpret(self, user_id: str) -> str:
```

**Strength Analysis Functions:**
1. `calculate_astakavarga_points()` - Point calculations
2. `analyze_house_strengths()` - House-wise analysis
3. `get_planetary_contributions()` - Planet contributions
4. `format_astakavarga_data()` - Data structuring
5. `compose_astakavarga_prompt()` - Strength-focused prompting

##### Step 6: Database Storage for New Interpretations
```python
for chart_type, interpretation in new_interpretations.items():
    await interpretations_service.store_interpretation(
        user_id=user_id,
        chart_type=chart_type,
        interpretation=interpretation,
        raw_data=chart_raw_data.get(chart_type),
        metadata=chart_metadata.get(chart_type)
    )
```

##### Step 7: Context Assembly
```python
all_interpretations = {**existing_interpretations, **new_interpretations}
full_interpreted_context = format_chart_context(all_interpretations, user_data)
```

**format_chart_context() Dependencies:**
- Data serialization functions
- Template formatting
- Context optimization for LLM consumption

##### Step 8: Conversation Handling
```python
return await handle_astrology_conversation(
    user_id=user_id,
    question=question,
    full_interpreted_context=full_interpreted_context,
    thread_id=thread_id,
    conversation_id=conversation_id
)
```

#### Secondary Function: `handle_astrology_conversation()`

```python
async def handle_astrology_conversation(
    user_id: str,
    question: str,
    full_interpreted_context: str,
    thread_id: Optional[str] = None,
    conversation_id: Optional[str] = None
) -> dict:
```

**Function Logic:**
1. **New Conversation Check**: If no thread_id provided
2. **OpenAI Thread Creation**: First-time conversation setup
3. **Existing Thread Continuation**: Follow-up messages
4. **Response Processing**: Assistant reply handling

**Dependencies:**
- `start_assistant_thread_with_chart_context()` - New conversations
- `ask_in_thread()` - Existing conversations
- Both functions detailed in Layer 6

---

## Layer 5: Chart Interpretation System

### File: `app/services/mini_interpreters/chart_registry.py`

#### Registry Function: `get_interpreter()`

```python
def get_interpreter(chart_type: str) -> BaseMiniInterpreter:
    interpreters = {
        "natal": NatalMiniInterpreter,
        "transit": TransitMiniInterpreter,
        "d9": D9MiniInterpreter,
        "d10": D10MiniInterpreter,
        "dasha": DashaMiniInterpreter,
        "astakavarga": AstakavargaMiniInterpreter
    }
    return interpreters.get(chart_type)
```

### Base Interpreter Class: `BaseMiniInterpreter`

All interpreters inherit from this base class with standard methods:

#### Core Methods (Implemented by all subclasses):
1. `interpret(user_id: str) -> str` - Main interpretation function
2. `get_cached_interpretation()` - Redis cache check
3. `cache_interpretation()` - Redis cache storage
4. `format_data()` - Data preprocessing
5. `compose_prompt()` - LLM prompt creation
6. `call_openai()` - OpenAI API integration
7. `validate_response()` - Quality assurance

### Individual Interpreter Deep Dive:

#### Natal Chart Interpreter

**File**: `app/services/mini_interpreters/natal_interpreter.py`

##### Core Function: `interpret()`
```python
async def interpret(self, user_id: str) -> str:
    # Step 1: Cache check
    cached = await self.get_cached_interpretation(user_id, "natal")
    if cached:
        return cached
    
    # Step 2: Data retrieval
    chart_data = await self.get_natal_chart_data(user_id)
    
    # Step 3: Data formatting
    formatted_data = self.format_natal_data(chart_data)
    
    # Step 4: OpenAI call
    interpretation = await self.call_openai_for_natal(formatted_data)
    
    # Step 5: Caching and storage
    await self.cache_interpretation(user_id, "natal", interpretation)
    
    return interpretation
```

##### Supporting Functions:
1. **`get_natal_chart_data()`**
   - Fetches from Astro Engine API
   - Handles birth time calculations
   - Manages coordinate conversions

2. **`format_natal_data()`**
   - Planetary positions formatting
   - House calculations
   - Aspect calculations
   - Sign and nakshatra assignments

3. **`compose_natal_prompt()`**
   - Specialized prompt for natal interpretation
   - Includes personality analysis focus
   - Incorporates Vedic astrology principles

4. **`call_openai_for_natal()`**
   - OpenAI API integration
   - Model selection (gpt-4o-mini)
   - Token usage tracking
   - Error handling

#### Transit Chart Interpreter

**File**: `app/services/mini_interpreters/transit_interpreter.py`

##### Additional Functions Unique to Transit:
1. **`get_current_planetary_positions()`**
   - Real-time planetary data
   - Ephemeris calculations
   - Time zone handling

2. **`calculate_transit_to_natal_aspects()`**
   - Cross-chart aspect calculations
   - Orb considerations
   - Aspect strength analysis

3. **`analyze_transit_timing()`**
   - Duration calculations
   - Peak influence periods
   - Retrograde considerations

#### D9 (Navamsa) Interpreter

**File**: `app/services/mini_interpreters/d9_interpreter.py`

##### Specialized D9 Functions:
1. **`calculate_navamsa_positions()`**
   - D9 divisional calculations
   - 3°20' division logic
   - Planetary placement in D9

2. **`analyze_d9_strength()`**
   - Vargottama analysis
   - Exaltation/debilitation in D9
   - Strength modifications

3. **`marriage_compatibility_analysis()`**
   - 7th house analysis
   - Venus/Mars positions
   - Partnership indicators

#### D10 (Dasamsa) Interpreter

**File**: `app/services/mini_interpreters/d10_interpreter.py`

##### Career-Specific Functions:
1. **`calculate_dasamsa_positions()`**
   - D10 divisional calculations
   - Career house analysis
   - Professional indicators

2. **`analyze_career_timing()`**
   - Professional milestone timing
   - Career change indicators
   - Success period analysis

#### Dasha Interpreter

**File**: `app/services/mini_interpreters/dasha_interpreter.py`

##### Time Period Functions:
1. **`calculate_vimshottari_dasha()`**
   - 120-year cycle calculations
   - Current period identification
   - Future period predictions

2. **`get_current_dasha_details()`**
   - Mahadasha analysis
   - Antardasha breakdown
   - Pratyantardasha details

3. **`analyze_dasha_effects()`**
   - Planetary period influences
   - House activation patterns
   - Transit interactions

#### Astakavarga Interpreter

**File**: `app/services/mini_interpreters/astakavarga_interpreter.py`

##### Strength Analysis Functions:
1. **`calculate_astakavarga_points()`**
   - 8-planet contribution system
   - House-wise point calculation
   - Total strength assessment

2. **`analyze_house_potentials()`**
   - High-scoring house analysis
   - Low-scoring house challenges
   - Remedial measures

---

## Layer 6: OpenAI Integration

### File: `app/services/openai/astrology_assistant.py`

#### Primary Function: `start_assistant_thread_with_chart_context()`

```python
async def start_assistant_thread_with_chart_context(
    user_id: str,
    question: str,
    full_interpreted_context: str,
    conversation_title: str = None,
    metadata: dict = None,
    thread_id: str = None,
    conversation_id: str = None
) -> dict:
```

**Complete Function Breakdown:**

##### Step 1: Assistant Assignment
```python
router = await get_user_session_router()
assignment = await router.assign_user(user_id)
assigned_assistant_id, assigned_api_key = assignment
```

**Dependencies:**
- `get_user_session_router()` - Session management
- `UserSessionRouter.assign_user()` - Load balancing
- Assistant pool management

##### Step 2: OpenAI Client Initialization
```python
openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
```

##### Step 3: Thread Management
```python
thread_service = await ThreadService.create()
if not thread_id:
    thread = openai_client.beta.threads.create()
    thread_id = thread.id
    await thread_service.create_thread(
        thread_id=thread_id,
        user_id=user_id,
        assistant_id=assigned_assistant_id,
        title=conversation_title or "Chat"
    )
```

**Dependencies:**
- `ThreadService.create()` - Database service factory
- `openai_client.beta.threads.create()` - OpenAI API
- `thread_service.create_thread()` - Database storage

##### Step 4: Conversation Creation
```python
if not conversation_id:
    conv_service = await ConversationService.create()
    conversation = await conv_service.create_conversation(
        user_id=user_id, 
        title=conversation_title or "Chat",
        thread_id=thread_id,
        assistant_id=assigned_assistant_id
    )
    conversation_id = conversation["id"]
```

##### Step 5: Message History Check
```python
messages_resp = openai_client.beta.threads.messages.list(thread_id=thread_id)
user_messages = [msg for msg in (messages_resp.data or []) if msg.role == "user"]
is_first_message = len(user_messages) == 0
```

##### Step 6: Context Injection (First Message Only)
```python
if is_first_message:
    current_date = datetime.now().strftime("%B %d, %Y")
    current_weekday = datetime.now().strftime("%A")
    current_time = datetime.now().strftime("%I:%M %p")
    
    combined_first_message = f"""[MASSIVE SYSTEM PROMPT WITH FULL CONTEXT]
    Chart Context: {full_interpreted_context}
    User Question: {question}
    """
    
    openai_client.beta.threads.messages.create(
        thread_id=thread_id,
        role="user",
        content=combined_first_message,
    )
```

##### Step 7: Message Storage
```python
msg_service = await MessageService.create()
await msg_service.create_message(
    user_id=user_id,
    thread_id=thread_id,
    role="user",
    content=question,
    metadata={"thread_id": thread_id, "assistant_id": assigned_assistant_id}
)
```

##### Step 8: Assistant Execution
```python
run = openai_client.beta.threads.runs.create(
    thread_id=thread_id,
    assistant_id=assigned_assistant_id
)
```

##### Step 9: Polling for Completion
```python
max_polls = 120  # 2 minutes max
poll_count = 0

while poll_count < max_polls:
    run_status = openai_client.beta.threads.runs.retrieve(thread_id=thread_id, run_id=run.id)
    if run_status.status == "completed":
        # Token usage tracking
        usage = run_status.usage
        if usage:
            monitor = get_token_monitor()
            monitor.log_usage(
                user_id=user_id,
                query_type="CONVERSATION",
                prompt_tokens=usage.prompt_tokens,
                completion_tokens=usage.completion_tokens,
                total_tokens=usage.total_tokens,
                was_cached=False,
                query=question,
                model=settings.OPENAI_MODEL
            )
        break
    elif run_status.status in ("failed", "cancelled"):
        raise OpenAIError(f"OpenAI Assistant run failed: {run_status.status}")
    
    await asyncio.sleep(1)
    poll_count += 1
```

##### Step 10: Response Extraction
```python
MAX_RETRIES = 60
DELAY = 1
assistant_reply = None

await asyncio.sleep(0.5)

for attempt in range(MAX_RETRIES):
    messages_resp = openai_client.beta.threads.messages.list(thread_id=thread_id)
    assistant_messages = [msg for msg in (messages_resp.data or []) if msg.role == "assistant"]
    assistant_messages.sort(key=lambda x: getattr(x, 'created_at', ''))
    
    if assistant_messages:
        latest = assistant_messages[-1]
        if hasattr(latest, "content") and latest.content and len(latest.content) > 0:
            if hasattr(latest.content[0], "text") and latest.content[0].text:
                assistant_reply = latest.content[0].text.value
                break
    
    await asyncio.sleep(DELAY)
```

##### Step 11: Response Storage
```python
await msg_service.create_message(
    user_id=user_id,
    thread_id=thread_id,
    role="assistant",
    content=assistant_reply,
    metadata={"thread_id": thread_id, "assistant_id": assigned_assistant_id}
)
```

##### Step 12: Return Response
```python
return {
    "assistant_response": assistant_reply,
    "thread_id": thread_id,
    "conversation_id": conversation_id,
    "assistant_id": assigned_assistant_id,
    "user_message": question,
    "prompt": cache_prompt
}
```

#### Secondary Function: `ask_in_thread()`

```python
async def ask_in_thread(
    user_id: str, 
    conversation_id: str, 
    question: str, 
    full_interpreted_context: str = None, 
    metadata: dict = None
) -> dict:
```

**Function Flow (Simplified):**
1. Get conversation to retrieve thread_id
2. Get or assign assistant session
3. Add user message to existing thread
4. Run assistant with full thread history
5. Extract and store response
6. Return response data

**Key Differences from start_assistant_thread_with_chart_context():**
- No new thread creation
- No massive context injection (uses existing thread history)
- Session validation and recovery
- Thread binding updates

---

## Layer 7: Database Services

### Supabase Client Management

#### File: `app/services/supabase/client.py`

##### Core Function: `get_supabase_client()`
```python
async def get_supabase_client():
    if _supabase_client is None:
        _supabase_client = create_client(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)
    return _supabase_client
```

### Individual Database Services:

#### 1. Conversations Service

**File**: `app/services/supabase/conversations_service.py`

##### Class: `ConversationService`

###### Factory Method:
```python
@classmethod
async def create(cls):
    supabase_client = await get_supabase_client()
    return cls(supabase_client)
```

###### Core Methods:

**`create_conversation()`**
```python
async def create_conversation(self, user_id: str, title: str, thread_id: str = None, assistant_id: str = None) -> dict:
    conversation_data = {
        "user_id": user_id,
        "title": title,
        "thread_id": thread_id or str(uuid.uuid4()),
        "assistant_id": assistant_id,
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat()
    }
    
    response = await self.supabase.table("conversations").insert(conversation_data).execute()
    return response.data[0]
```

**`get_conversation()`**
```python
async def get_conversation(self, conversation_id: str) -> Optional[dict]:
    response = await self.supabase.table("conversations").select("*").eq("id", conversation_id).execute()
    return response.data[0] if response.data else None
```

**`get_user_conversations()`**
```python
async def get_user_conversations(self, user_id: str) -> List[dict]:
    response = await self.supabase.table("conversations").select("*").eq("user_id", user_id).order("created_at", desc=True).execute()
    return response.data
```

#### 2. Messages Service

**File**: `app/services/supabase/messages_service.py`

##### Class: `MessageService`

###### Core Methods:

**`create_message()`**
```python
async def create_message(self, user_id: str, thread_id: str, role: str, content: str, metadata: dict = None) -> dict:
    message_data = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "thread_id": thread_id,
        "role": role,
        "content": content,
        "metadata": metadata or {},
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat()
    }
    
    response = await self.supabase.table("messages").insert(message_data).execute()
    return response.data[0]
```

**`get_thread_messages()`**
```python
async def get_thread_messages(self, thread_id: str) -> List[dict]:
    response = await self.supabase.table("messages").select("*").eq("thread_id", thread_id).order("created_at", desc=False).execute()
    return response.data
```

#### 3. Threads Service

**File**: `app/services/supabase/threads_service.py`

##### Class: `ThreadService`

###### Core Methods:

**`create_thread()`**
```python
async def create_thread(self, thread_id: str, user_id: str, assistant_id: str, title: str = None) -> dict:
    thread_data = {
        "thread_id": thread_id,
        "user_id": user_id,
        "assistant_id": assistant_id,
        "title": title or "Chat",
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat()
    }
    
    response = await self.supabase.table("threads").insert(thread_data).execute()
    return response.data[0]
```

**`thread_exists()`**
```python
async def thread_exists(self, thread_id: str) -> bool:
    response = await self.supabase.table("threads").select("thread_id").eq("thread_id", thread_id).execute()
    return len(response.data) > 0
```

#### 4. Interpreted Charts Service

**File**: `app/services/supabase/interpreted_charts_service.py`

##### Class: `InterpretedChartsService`

###### Core Methods:

**`store_interpretation()`**
```python
async def store_interpretation(self, user_id: str, chart_type: str, interpretation: str, raw_data: dict = None, metadata: dict = None) -> dict:
    chart_data = {
        "user_id": user_id,
        "chart_type": chart_type,
        "interpretation": interpretation,
        "raw_data": raw_data or {},
        "metadata": metadata or {},
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat()
    }
    
    # Check if interpretation already exists
    existing = await self.get_interpretation(user_id, chart_type)
    if existing:
        # Update existing
        response = await self.supabase.table("interpreted_charts").update(chart_data).eq("user_id", user_id).eq("chart_type", chart_type).execute()
    else:
        # Insert new
        response = await self.supabase.table("interpreted_charts").insert(chart_data).execute()
    
    return response.data[0]
```

**`get_user_interpretations()`**
```python
async def get_user_interpretations(self, user_id: str) -> List[dict]:
    response = await self.supabase.table("interpreted_charts").select("*").eq("user_id", user_id).execute()
    return response.data
```

**`get_interpretation()`**
```python
async def get_interpretation(self, user_id: str, chart_type: str) -> Optional[dict]:
    response = await self.supabase.table("interpreted_charts").select("*").eq("user_id", user_id).eq("chart_type", chart_type).execute()
    return response.data[0] if response.data else None
```

---

## Layer 8: Caching & Performance

### Redis Integration

#### Connection Management
```python
redis_client = redis.Redis.from_url(
    settings.REDIS_URL,
    max_connections=settings.REDIS_CONNECTION_POOL_SIZE,
    socket_keepalive=settings.REDIS_SOCKET_KEEPALIVE,
    socket_timeout=settings.REDIS_TIMEOUT,
    decode_responses=True
)
```

#### Circuit Breaker Pattern
```python
redis_circuit_breaker = CircuitBreaker(
    fail_max=3,
    reset_timeout=60,
    success_threshold=1,
    exclude=[redis.RedisError, redis.ConnectionError, redis.TimeoutError]
)
```

### Caching Layers:

#### 1. WebSocket Connection State
- **Key Pattern**: `{WS_REDIS_KEY_PREFIX}:{user_id}`
- **Data**: Connection metadata, session info
- **TTL**: `WS_CONNECTION_TTL` seconds

#### 2. Chart Interpretation Cache
- **Key Pattern**: `chart_interpretation:{user_id}:{chart_type}`
- **Data**: Interpreted chart text
- **TTL**: 24 hours (configurable)

#### 3. Session Management
- **Key Pattern**: `user_session:{user_id}`
- **Data**: Assistant assignment, thread bindings
- **TTL**: Session duration

#### 4. Token Usage Tracking
- **Key Pattern**: `token_usage:{user_id}:{date}`
- **Data**: Daily token consumption
- **TTL**: 30 days

### Performance Monitoring

#### Token Monitor Service
**File**: `app/services/token_monitor.py`

##### Core Function: `log_usage()`
```python
def log_usage(self, user_id: str, query_type: str, prompt_tokens: int, completion_tokens: int, total_tokens: int, was_cached: bool, query: str, model: str):
    usage_data = {
        "user_id": user_id,
        "query_type": query_type,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "was_cached": was_cached,
        "query": query,
        "model": model,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    # Store in Redis with daily aggregation
    daily_key = f"token_usage:{user_id}:{datetime.utcnow().strftime('%Y-%m-%d')}"
    self.redis_client.lpush(daily_key, json.dumps(usage_data))
    self.redis_client.expire(daily_key, 86400 * 30)  # 30 days
```

---

## Flow Diagrams

### 1. Complete Request Flow

```mermaid
sequenceDiagram
    participant Client as WebSocket Client
    participant WSRoute as WebSocket Route
    participant ConnMgr as Connection Manager
    participant MsgHandler as Message Handler
    participant Bootstrap as Session Bootstrap
    participant Interpreters as Chart Interpreters
    participant OpenAI as OpenAI Assistant
    participant Database as Supabase Database
    participant Redis as Redis Cache

    Client->>WSRoute: WebSocket Connection Request
    WSRoute->>ConnMgr: connect(websocket, user_id)
    ConnMgr->>Redis: Store connection metadata
    WSRoute->>MsgHandler: get_message_handler()
    
    Client->>WSRoute: Send JSON message
    WSRoute->>MsgHandler: handle_message()
    MsgHandler->>Bootstrap: initialize_session()
    
    Bootstrap->>Database: Get user profile
    Bootstrap->>Database: Get existing chart interpretations
    
    loop For each missing chart type
        Bootstrap->>Interpreters: get_interpreter(chart_type)
        Interpreters->>Redis: Check cache
        alt Cache miss
            Interpreters->>OpenAI: Generate interpretation
            Interpreters->>Redis: Store in cache
            Interpreters->>Database: Store interpretation
        end
    end
    
    Bootstrap->>Bootstrap: Assemble full context
    Bootstrap->>OpenAI: start_assistant_thread_with_chart_context()
    
    OpenAI->>Database: Create/get thread
    OpenAI->>OpenAI: Process with GPT-4
    OpenAI->>Database: Store messages
    
    OpenAI-->>Bootstrap: Assistant response
    Bootstrap-->>MsgHandler: Response data
    MsgHandler->>WSRoute: Send response
    WSRoute->>Client: JSON response
```

### 2. Chart Interpretation Flow

```mermaid
flowchart TD
    A[initialize_session] --> B{Check existing interpretations}
    B --> C[Identify missing charts]
    C --> D[For each missing chart]
    
    D --> E[get_interpreter(chart_type)]
    E --> F{Chart Type?}
    
    F -->|natal| G[NatalMiniInterpreter]
    F -->|transit| H[TransitMiniInterpreter]
    F -->|d9| I[D9MiniInterpreter]
    F -->|d10| J[D10MiniInterpreter]
    F -->|dasha| K[DashaMiniInterpreter]
    F -->|astakavarga| L[AstakavargaMiniInterpreter]
    
    G --> M[interpret()]
    H --> M
    I --> M
    J --> M
    K --> M
    L --> M
    
    M --> N{Cache check}
    N -->|Hit| O[Return cached]
    N -->|Miss| P[Fetch chart data]
    P --> Q[Format data]
    Q --> R[Call OpenAI]
    R --> S[Store in cache & DB]
    S --> T[Return interpretation]
    
    O --> U[Combine all interpretations]
    T --> U
    U --> V[format_chart_context]
    V --> W[handle_astrology_conversation]
```

### 3. OpenAI Thread Management

```mermaid
stateDiagram-v2
    [*] --> CheckThread
    CheckThread --> NewThread : thread_id is None
    CheckThread --> ExistingThread : thread_id provided
    
    NewThread --> CreateThread : openai.threads.create()
    CreateThread --> RegisterThread : ThreadService.create_thread()
    RegisterThread --> CreateConversation
    CreateConversation --> FirstMessage
    
    ExistingThread --> ValidateThread : ThreadService.thread_exists()
    ValidateThread --> ContinueThread : Thread valid
    ValidateThread --> CreateThread : Thread not found
    
    FirstMessage --> InjectContext : Massive system prompt
    ContinueThread --> AddMessage : Just user question
    
    InjectContext --> StoreUserMessage
    AddMessage --> StoreUserMessage
    
    StoreUserMessage --> RunAssistant : openai.runs.create()
    RunAssistant --> PollCompletion : Check run status
    
    PollCompletion --> PollCompletion : status = in_progress
    PollCompletion --> ExtractResponse : status = completed
    PollCompletion --> HandleError : status = failed
    
    ExtractResponse --> StoreAssistantMessage
    StoreAssistantMessage --> [*]
    
    HandleError --> [*]
```

---

## Function Dependencies Map

### Complete Function Call Tree

```
assistant_websocket()
├── get_connection_manager()
├── verify_websocket_auth()
├── connection_manager.connect()
│   ├── websocket.accept()
│   ├── _store_connection_in_redis()
│   │   ├── redis_client.hset()
│   │   ├── redis_client.expire()
│   │   └── json.dumps()
│   └── performance tracking
├── message_handler.get_message_handler()
├── WebSocketInputMessage.model_validate()
├── handler.handle_message()
│   ├── initialize_session()
│   │   ├── get_supabase_client()
│   │   ├── supabase.table("users").select()
│   │   ├── InterpretedChartsService.create()
│   │   ├── interpretations_service.get_user_interpretations()
│   │   ├── For each missing chart:
│   │   │   ├── get_interpreter(chart_type)
│   │   │   │   ├── NatalMiniInterpreter.interpret()
│   │   │   │   │   ├── get_cached_interpretation()
│   │   │   │   │   ├── get_natal_chart_data()
│   │   │   │   │   ├── format_natal_data()
│   │   │   │   │   ├── compose_natal_prompt()
│   │   │   │   │   ├── openai.chat.completions.create()
│   │   │   │   │   ├── cache_interpretation()
│   │   │   │   │   └── store_in_database()
│   │   │   │   ├── TransitMiniInterpreter.interpret()
│   │   │   │   │   ├── get_cached_interpretation()
│   │   │   │   │   ├── get_current_planetary_positions()
│   │   │   │   │   ├── calculate_transit_aspects()
│   │   │   │   │   ├── format_transit_data()
│   │   │   │   │   ├── compose_transit_prompt()
│   │   │   │   │   ├── openai.chat.completions.create()
│   │   │   │   │   ├── cache_interpretation()
│   │   │   │   │   └── store_in_database()
│   │   │   │   ├── D9MiniInterpreter.interpret()
│   │   │   │   │   ├── get_cached_interpretation()
│   │   │   │   │   ├── calculate_navamsa_positions()
│   │   │   │   │   ├── analyze_d9_strength()
│   │   │   │   │   ├── format_d9_data()
│   │   │   │   │   ├── compose_d9_prompt()
│   │   │   │   │   ├── openai.chat.completions.create()
│   │   │   │   │   ├── cache_interpretation()
│   │   │   │   │   └── store_in_database()
│   │   │   │   ├── D10MiniInterpreter.interpret()
│   │   │   │   │   ├── get_cached_interpretation()
│   │   │   │   │   ├── calculate_dasamsa_positions()
│   │   │   │   │   ├── analyze_career_indicators()
│   │   │   │   │   ├── format_d10_data()
│   │   │   │   │   ├── compose_d10_prompt()
│   │   │   │   │   ├── openai.chat.completions.create()
│   │   │   │   │   ├── cache_interpretation()
│   │   │   │   │   └── store_in_database()
│   │   │   │   ├── DashaMiniInterpreter.interpret()
│   │   │   │   │   ├── get_cached_interpretation()
│   │   │   │   │   ├── calculate_vimshottari_dasha()
│   │   │   │   │   ├── get_current_dasha_details()
│   │   │   │   │   ├── format_dasha_data()
│   │   │   │   │   ├── compose_dasha_prompt()
│   │   │   │   │   ├── openai.chat.completions.create()
│   │   │   │   │   ├── cache_interpretation()
│   │   │   │   │   └── store_in_database()
│   │   │   │   └── AstakavargaMiniInterpreter.interpret()
│   │   │   │       ├── get_cached_interpretation()
│   │   │   │       ├── calculate_astakavarga_points()
│   │   │   │       ├── analyze_house_strengths()
│   │   │   │       ├── format_astakavarga_data()
│   │   │   │       ├── compose_astakavarga_prompt()
│   │   │   │       ├── openai.chat.completions.create()
│   │   │   │       ├── cache_interpretation()
│   │   │   │       └── store_in_database()
│   │   │   └── interpretations_service.store_interpretation()
│   │   ├── format_chart_context()
│   │   └── handle_astrology_conversation()
│   │       ├── start_assistant_thread_with_chart_context() [New conversation]
│   │       │   ├── get_user_session_router()
│   │       │   ├── router.assign_user()
│   │       │   ├── OpenAI(api_key)
│   │       │   ├── ThreadService.create()
│   │       │   ├── openai_client.beta.threads.create()
│   │       │   ├── thread_service.create_thread()
│   │       │   ├── router.bind_thread()
│   │       │   ├── ConversationService.create()
│   │       │   ├── conv_service.create_conversation()
│   │       │   ├── openai_client.beta.threads.messages.list()
│   │       │   ├── datetime.now().strftime() [Multiple calls]
│   │       │   ├── openai_client.beta.threads.messages.create()
│   │       │   ├── MessageService.create()
│   │       │   ├── msg_service.create_message()
│   │       │   ├── openai_client.beta.threads.runs.create()
│   │       │   ├── Polling loop:
│   │       │   │   ├── openai_client.beta.threads.runs.retrieve()
│   │       │   │   ├── get_token_monitor()
│   │       │   │   ├── monitor.log_usage()
│   │       │   │   └── asyncio.sleep()
│   │       │   ├── Response extraction loop:
│   │       │   │   ├── openai_client.beta.threads.messages.list()
│   │       │   │   └── asyncio.sleep()
│   │       │   └── msg_service.create_message() [Assistant response]
│   │       └── ask_in_thread() [Existing conversation]
│   │           ├── ConversationService.create()
│   │           ├── conv_service.get_conversation()
│   │           ├── get_user_session_router()
│   │           ├── router.get_session()
│   │           ├── router.assign_user() [If no session]
│   │           ├── router.bind_thread()
│   │           ├── OpenAI(api_key)
│   │           ├── MessageService.create()
│   │           ├── msg_service.create_message()
│   │           ├── openai_client.beta.threads.messages.create()
│   │           ├── openai_client.beta.threads.runs.create()
│   │           ├── Polling and response extraction (same as above)
│   │           └── msg_service.create_message() [Assistant response]
│   └── websocket.send_json()
├── connection_manager.set_conversation()
└── Error handling and cleanup
```

---

## Summary

This documentation provides a complete, function-by-function traceback of the WebSocket assistant flow. Every dependency, every function call, and every data transformation is documented with precise detail. 

### Key Takeaways:

1. **Modular Architecture**: Clean separation of concerns across 8 distinct layers
2. **Comprehensive Error Handling**: Circuit breakers, fallbacks, and graceful degradation
3. **Performance Optimization**: Multi-level caching, connection pooling, and async processing
4. **Scalability Features**: Redis-backed state management, load balancing, and connection distribution
5. **Complete Data Flow**: From WebSocket message to database storage and back to client

This system is excellently architected for RAG implementation, with clear extension points and robust infrastructure for handling complex astrological data processing at scale.
