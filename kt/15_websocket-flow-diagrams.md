# WebSocket Flow Visual Diagrams

**Document Version**: 1.0  
**Created**: September 7, 2025  
**Purpose**: Visual flow diagrams for WebSocket assistant traceback  
**Companion to**: 14_complete-websocket-traceback.md  

---

## 🎯 Visual Flow Diagrams

### 1. High-Level System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                               CLIENT LAYER                                      │
├─────────────────────────────────────────────────────────────────────────────────┤
│  WebSocket Client  →  JSON Message  →  Real-time Communication                  │
└─────────────────────────────────────────────────────────────────────────────────┘
                                        ↓
┌─────────────────────────────────────────────────────────────────────────────────┐
│                            API GATEWAY LAYER                                    │
├─────────────────────────────────────────────────────────────────────────────────┤
│  FastAPI WebSocket Route  →  JWT Auth  →  Input Validation  →  Routing          │
└─────────────────────────────────────────────────────────────────────────────────┘
                                        ↓
┌─────────────────────────────────────────────────────────────────────────────────┐
│                          CONNECTION MANAGEMENT                                  │
├─────────────────────────────────────────────────────────────────────────────────┤
│  Connection Manager  ←→  Redis State  ←→  Local Memory  ←→  Circuit Breaker     │
└─────────────────────────────────────────────────────────────────────────────────┘
                                        ↓
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           MESSAGE PROCESSING                                    │
├─────────────────────────────────────────────────────────────────────────────────┤
│  Message Handler  →  Session Bootstrap  →  Context Assembly                     │
└─────────────────────────────────────────────────────────────────────────────────┘
                                        ↓
┌─────────────────────────────────────────────────────────────────────────────────┐
│                         CHART INTERPRETATION                                    │
├─────────────────────────────────────────────────────────────────────────────────┤
│  Mini Interpreters  ←→  Chart Registry  ←→  Cache Layer  ←→  OpenAI             │
└─────────────────────────────────────────────────────────────────────────────────┘
                                        ↓
┌─────────────────────────────────────────────────────────────────────────────────┐
│                          CONVERSATION ENGINE                                    │
├─────────────────────────────────────────────────────────────────────────────────┤
│  OpenAI Assistant  ←→  Thread Management  ←→  Session Router  ←→  Token Monitor │
└─────────────────────────────────────────────────────────────────────────────────┘
                                        ↓
┌─────────────────────────────────────────────────────────────────────────────────┐
│                            DATA PERSISTENCE                                     │
├─────────────────────────────────────────────────────────────────────────────────┤
│  Supabase/PostgreSQL  ←→  Database Services  ←→  CRUD Operations                │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 2. Detailed Function Call Flow

```
WebSocket Request Received
│
├─── assistant_websocket()
│    │
│    ├─── Dependency Injection
│    │    ├─── get_connection_manager() → ConnectionManager()
│    │    └─── verify_websocket_auth() → JWT validation
│    │
│    ├─── Connection Establishment
│    │    ├─── websocket.accept()
│    │    └─── connection_manager.connect()
│    │         ├─── Store in local_connections[user_id]
│    │         ├─── _store_connection_in_redis()
│    │         │    ├─── redis_client.hset()
│    │         │    ├─── redis_client.expire()
│    │         │    └─── Circuit breaker protection
│    │         └─── Performance tracking
│    │
│    ├─── Message Handler Setup
│    │    └─── message_handler.get_message_handler()
│    │         └─── MessageHandler(connection_manager)
│    │
│    └─── Message Processing Loop
│         ├─── websocket.receive_json()
│         ├─── WebSocketInputMessage.model_validate()
│         ├─── Ping/Pong handling
│         └─── handler.handle_message()
│              │
│              ├─── Extract message data
│              │    ├─── question = validated_data.question
│              │    ├─── thread_id = validated_data.thread_id
│              │    └─── conversation_id = validated_data.conversation_id
│              │
│              ├─── initialize_session()
│              │    │
│              │    ├─── User Profile Retrieval
│              │    │    ├─── get_supabase_client()
│              │    │    └─── supabase.table("users").select()
│              │    │
│              │    ├─── Chart Interpretations Retrieval
│              │    │    ├─── InterpretedChartsService.create()
│              │    │    └─── service.get_user_interpretations()
│              │    │
│              │    ├─── Missing Chart Processing
│              │    │    └─── For each missing chart type:
│              │    │         ├─── get_interpreter(chart_type)
│              │    │         │    └─── Chart Registry Lookup
│              │    │         │         ├─── "natal" → NatalMiniInterpreter
│              │    │         │         ├─── "transit" → TransitMiniInterpreter
│              │    │         │         ├─── "d9" → D9MiniInterpreter
│              │    │         │         ├─── "d10" → D10MiniInterpreter
│              │    │         │         ├─── "dasha" → DashaMiniInterpreter
│              │    │         │         └─── "astakavarga" → AstakavargaMiniInterpreter
│              │    │         │
│              │    │         └─── interpreter.interpret(user_id)
│              │    │              ├─── get_cached_interpretation()
│              │    │              │    └─── redis.get(cache_key)
│              │    │              │
│              │    │              ├─── Cache Miss Path:
│              │    │              │    ├─── get_chart_data()
│              │    │              │    │    └─── Astro Engine API / JSON files
│              │    │              │    ├─── format_data()
│              │    │              │    │    └─── Chart-specific formatting
│              │    │              │    ├─── compose_prompt()
│              │    │              │    │    └─── Chart-specific prompts
│              │    │              │    ├─── openai.chat.completions.create()
│              │    │              │    │    ├─── Model: gpt-4o-mini
│              │    │              │    │    ├─── Specialized system prompt
│              │    │              │    │    └─── Chart data injection
│              │    │              │    ├─── cache_interpretation()
│              │    │              │    │    └─── redis.set(cache_key, result)
│              │    │              │    └─── store_in_database()
│              │    │              │         └─── InterpretedChartsService.store()
│              │    │              │
│              │    │              └─── Return interpretation text
│              │    │
│              │    ├─── Context Assembly
│              │    │    ├─── Combine all interpretations
│              │    │    ├─── format_chart_context()
│              │    │    └─── Create full_interpreted_context
│              │    │
│              │    └─── handle_astrology_conversation()
│              │         │
│              │         ├─── New Conversation Path:
│              │         │    └─── start_assistant_thread_with_chart_context()
│              │         │         │
│              │         │         ├─── Assistant Assignment
│              │         │         │    ├─── get_user_session_router()
│              │         │         │    ├─── router.assign_user()
│              │         │         │    └─── Load balancing logic
│              │         │         │
│              │         │         ├─── OpenAI Client Setup
│              │         │         │    └─── OpenAI(api_key=settings.OPENAI_API_KEY)
│              │         │         │
│              │         │         ├─── Thread Management
│              │         │         │    ├─── ThreadService.create()
│              │         │         │    ├─── openai_client.beta.threads.create()
│              │         │         │    ├─── thread_service.create_thread()
│              │         │         │    └─── router.bind_thread()
│              │         │         │
│              │         │         ├─── Conversation Creation
│              │         │         │    ├─── ConversationService.create()
│              │         │         │    └─── service.create_conversation()
│              │         │         │
│              │         │         ├─── Message History Check
│              │         │         │    ├─── openai_client.beta.threads.messages.list()
│              │         │         │    └─── Determine if first message
│              │         │         │
│              │         │         ├─── Context Injection (First Message Only)
│              │         │         │    ├─── datetime.now().strftime() calls
│              │         │         │    ├─── Massive system prompt creation
│              │         │         │    ├─── Chart context embedding
│              │         │         │    └─── openai_client.beta.threads.messages.create()
│              │         │         │
│              │         │         ├─── User Message Storage
│              │         │         │    ├─── MessageService.create()
│              │         │         │    └─── service.create_message() [user]
│              │         │         │
│              │         │         ├─── Assistant Execution
│              │         │         │    ├─── openai_client.beta.threads.runs.create()
│              │         │         │    └─── assistant_id from session router
│              │         │         │
│              │         │         ├─── Completion Polling
│              │         │         │    ├─── Polling loop (max 120 iterations)
│              │         │         │    ├─── openai_client.beta.threads.runs.retrieve()
│              │         │         │    ├─── Status checking (completed/failed/cancelled)
│              │         │         │    ├─── Token usage tracking
│              │         │         │    │    ├─── get_token_monitor()
│              │         │         │    │    └─── monitor.log_usage()
│              │         │         │    └─── asyncio.sleep(1) [non-blocking]
│              │         │         │
│              │         │         ├─── Response Extraction
│              │         │         │    ├─── Response polling (max 60 retries)
│              │         │         │    ├─── openai_client.beta.threads.messages.list()
│              │         │         │    ├─── Filter assistant messages
│              │         │         │    ├─── Sort by created_at timestamp
│              │         │         │    ├─── Extract latest message content
│              │         │         │    └─── asyncio.sleep(1) [between retries]
│              │         │         │
│              │         │         ├─── Assistant Message Storage
│              │         │         │    └─── service.create_message() [assistant]
│              │         │         │
│              │         │         └─── Return Response Data
│              │         │              ├─── assistant_response
│              │         │              ├─── thread_id
│              │         │              ├─── conversation_id
│              │         │              ├─── assistant_id
│              │         │              ├─── user_message
│              │         │              └─── prompt
│              │         │
│              │         └─── Existing Conversation Path:
│              │              └─── ask_in_thread()
│              │                   ├─── Get conversation → thread_id
│              │                   ├─── Session validation/recovery
│              │                   ├─── Thread binding updates
│              │                   ├─── Add user message to thread
│              │                   ├─── Run assistant (same polling logic)
│              │                   └─── Extract and store response
│              │
│              ├─── Response Processing
│              │    ├─── assistant_response = session_data.get("assistant_response")
│              │    ├─── response_thread_id = session_data.get("thread_id")
│              │    └─── response_conversation_id = session_data.get("conversation_id")
│              │
│              ├─── WebSocket Response Delivery
│              │    └─── websocket.send_json({
│              │         "type": "assistant_response",
│              │         "data": {
│              │             "reply": assistant_response,
│              │             "thread_id": response_thread_id,
│              │             "conversation_id": response_conversation_id
│              │         }
│              │    })
│              │
│              └─── State Management
│                   └─── connection_manager.set_conversation()
│                        └─── Update user conversation mapping
```

### 3. Chart Interpreter Factory Pattern

```
get_interpreter(chart_type)
│
├─── Chart Registry Lookup
│    ├─── interpreters = {
│    │    "natal": NatalMiniInterpreter,
│    │    "transit": TransitMiniInterpreter,
│    │    "d9": D9MiniInterpreter,
│    │    "d10": D10MiniInterpreter,
│    │    "dasha": DashaMiniInterpreter,
│    │    "astakavarga": AstakavargaMiniInterpreter
│    │    }
│    └─── return interpreters.get(chart_type)
│
└─── interpreter.interpret(user_id)
     │
     ├─── Standard Flow (All Interpreters)
     │    ├─── get_cached_interpretation()
     │    │    └─── redis.get(f"chart_interpretation:{user_id}:{chart_type}")
     │    │
     │    ├─── Cache Hit: Return cached result
     │    │
     │    └─── Cache Miss: Generate new interpretation
     │         ├─── get_chart_data() [Interpreter-specific]
     │         ├─── format_data() [Interpreter-specific]
     │         ├─── compose_prompt() [Interpreter-specific]
     │         ├─── call_openai() [Standardized]
     │         ├─── cache_interpretation()
     │         └─── store_in_database()
     │
     ├─── NatalMiniInterpreter Specific Functions
     │    ├─── get_natal_chart_data()
     │    │    ├─── Astro Engine API call
     │    │    ├─── Birth time validation
     │    │    └─── Coordinate calculations
     │    ├─── format_natal_data()
     │    │    ├─── Planetary positions
     │    │    ├─── House calculations
     │    │    ├─── Aspect calculations
     │    │    └─── Sign/nakshatra assignments
     │    └─── compose_natal_prompt()
     │         ├─── Personality analysis focus
     │         ├─── Vedic astrology principles
     │         └─── Birth chart interpretation guidelines
     │
     ├─── TransitMiniInterpreter Specific Functions
     │    ├─── get_current_planetary_positions()
     │    │    ├─── Real-time ephemeris data
     │    │    ├─── Time zone handling
     │    │    └─── Planetary speed calculations
     │    ├─── calculate_transit_to_natal_aspects()
     │    │    ├─── Cross-chart comparisons
     │    │    ├─── Orb considerations
     │    │    └─── Aspect strength analysis
     │    └─── compose_transit_prompt()
     │         ├─── Current influences focus
     │         ├─── Timing and duration
     │         └─── Practical guidance
     │
     ├─── D9MiniInterpreter Specific Functions
     │    ├─── calculate_navamsa_positions()
     │    │    ├─── 3°20' division calculations
     │    │    ├─── D9 planetary placements
     │    │    └─── Vargottama identification
     │    ├─── analyze_d9_strength()
     │    │    ├─── Planetary dignity in D9
     │    │    ├─── Exaltation/debilitation
     │    │    └─── Strength modifications
     │    └─── compose_d9_prompt()
     │         ├─── Marriage/relationship focus
     │         ├─── Spiritual inclinations
     │         └─── Soul-level analysis
     │
     ├─── D10MiniInterpreter Specific Functions
     │    ├─── calculate_dasamsa_positions()
     │    │    ├─── D10 divisional calculations
     │    │    ├─── 3° division logic
     │    │    └─── Career house emphasis
     │    ├─── analyze_career_indicators()
     │    │    ├─── 10th house analysis
     │    │    ├─── Professional aptitudes
     │    │    └─── Success indicators
     │    └─── compose_d10_prompt()
     │         ├─── Career guidance focus
     │         ├─── Professional timing
     │         └─── Success strategies
     │
     ├─── DashaMiniInterpreter Specific Functions
     │    ├─── calculate_vimshottari_dasha()
     │    │    ├─── 120-year cycle calculations
     │    │    ├─── Moon nakshatra-based start
     │    │    └─── Proportional period calculation
     │    ├─── get_current_dasha_details()
     │    │    ├─── Mahadasha identification
     │    │    ├─── Antardasha calculation
     │    │    ├─── Pratyantardasha details
     │    │    └─── Remaining period duration
     │    └─── compose_dasha_prompt()
     │         ├─── Time period focus
     │         ├─── Planetary influences
     │         └─── Life phase analysis
     │
     └─── AstakavargaMiniInterpreter Specific Functions
          ├─── calculate_astakavarga_points()
          │    ├─── 8-planet contribution system
          │    ├─── House-wise point calculation
          │    └─── Kakshya analysis
          ├─── analyze_house_strengths()
          │    ├─── High-scoring house benefits
          │    ├─── Low-scoring house challenges
          │    └─── Planetary strengths/weaknesses
          └─── compose_astakavarga_prompt()
               ├─── Strength-based analysis
               ├─── Timing and results
               └─── Remedial guidance
```

### 4. Database Service Architecture

```
Database Layer Access Pattern
│
├─── Supabase Client Management
│    ├─── get_supabase_client()
│    │    ├─── Singleton pattern
│    │    ├─── Connection pooling
│    │    └─── Authentication handling
│    │
│    └─── Service Factory Pattern
│         ├─── ConversationService.create()
│         ├─── MessageService.create()
│         ├─── ThreadService.create()
│         └─── InterpretedChartsService.create()
│
├─── ConversationService Operations
│    ├─── create_conversation()
│    │    ├─── Generate UUID
│    │    ├─── Link to thread_id
│    │    ├─── Link to assistant_id
│    │    └─── supabase.table("conversations").insert()
│    ├─── get_conversation()
│    │    └─── supabase.table("conversations").select().eq("id", conversation_id)
│    └─── get_user_conversations()
│         └─── supabase.table("conversations").select().eq("user_id", user_id)
│
├─── MessageService Operations
│    ├─── create_message()
│    │    ├─── Generate message UUID
│    │    ├─── Role assignment (user/assistant)
│    │    ├─── Metadata attachment
│    │    └─── supabase.table("messages").insert()
│    └─── get_thread_messages()
│         └─── supabase.table("messages").select().eq("thread_id", thread_id)
│
├─── ThreadService Operations
│    ├─── create_thread()
│    │    ├─── Link OpenAI thread_id
│    │    ├─── Link to user_id
│    │    ├─── Link to assistant_id
│    │    └─── supabase.table("threads").insert()
│    └─── thread_exists()
│         └─── supabase.table("threads").select().eq("thread_id", thread_id)
│
└─── InterpretedChartsService Operations
     ├─── store_interpretation()
     │    ├─── Check for existing interpretation
     │    ├─── Update if exists, insert if new
     │    ├─── Include raw_data and metadata
     │    └─── supabase.table("interpreted_charts").upsert()
     ├─── get_user_interpretations()
     │    └─── supabase.table("interpreted_charts").select().eq("user_id", user_id)
     └─── get_interpretation()
          └─── supabase.table("interpreted_charts").select()
               .eq("user_id", user_id).eq("chart_type", chart_type)
```

### 5. Redis Caching Strategy

```
Redis Caching Architecture
│
├─── Connection State Management
│    ├─── Key Pattern: {WS_REDIS_KEY_PREFIX}:{user_id}
│    ├─── Data Structure: Hash
│    ├─── Fields:
│    │    ├─── metadata: JSON connection info
│    │    ├─── connection_id: Unique identifier
│    │    ├─── connected_at: Timestamp
│    │    ├─── process_id: Process identifier
│    │    ├─── last_activity: Activity timestamp
│    │    └─── session_data: Session information
│    ├─── TTL: WS_CONNECTION_TTL seconds
│    └─── Circuit Breaker Protection
│
├─── Chart Interpretation Cache
│    ├─── Key Pattern: chart_interpretation:{user_id}:{chart_type}
│    ├─── Data Structure: String (JSON)
│    ├─── Content: Full interpretation text
│    ├─── TTL: 24 hours (configurable)
│    └─── Cache Invalidation: Manual or TTL-based
│
├─── Session Management Cache
│    ├─── Key Pattern: user_session:{user_id}
│    ├─── Data Structure: Hash
│    ├─── Fields:
│    │    ├─── assigned_assistant_id: Assistant identifier
│    │    ├─── assigned_api_key: API key (if different)
│    │    ├─── thread_id: Current thread identifier
│    │    └─── session_start: Session start timestamp
│    └─── TTL: Session duration
│
├─── Token Usage Tracking
│    ├─── Key Pattern: token_usage:{user_id}:{date}
│    ├─── Data Structure: List
│    ├─── Content: JSON usage records
│    ├─── TTL: 30 days
│    └─── Daily Aggregation Logic
│
└─── Circuit Breaker Implementation
     ├─── Failure Threshold: 3 consecutive errors
     ├─── Reset Timeout: 60 seconds
     ├─── Success Threshold: 1 successful operation
     ├─── Excluded Exceptions: RedisError, ConnectionError, TimeoutError
     └─── Fallback Strategy: Memory storage
```

### 6. Error Handling & Recovery Flow

```
Error Handling Strategy
│
├─── WebSocket Level Errors
│    ├─── Connection Failures
│    │    ├─── Graceful disconnect handling
│    │    ├─── Resource cleanup
│    │    └─── Error message delivery
│    ├─── Authentication Errors
│    │    ├─── JWT validation failures
│    │    ├─── Token expiration handling
│    │    └─── Graceful fallback options
│    └─── Input Validation Errors
│         ├─── Pydantic validation failures
│         ├─── create_validation_error_response()
│         └─── User-friendly error messages
│
├─── Redis Circuit Breaker
│    ├─── Connection Monitoring
│    ├─── Automatic Failover
│    ├─── Memory Fallback Activation
│    └─── Recovery Detection
│
├─── OpenAI API Errors
│    ├─── Rate Limiting
│    │    ├─── Exponential backoff
│    │    ├─── Queue management
│    │    └─── User notification
│    ├─── Assistant Run Failures
│    │    ├─── Status monitoring
│    │    ├─── Timeout handling
│    │    └─── Error propagation
│    └─── Response Extraction Issues
│         ├─── Retry mechanisms
│         ├─── Content validation
│         └─── Fallback responses
│
├─── Database Connection Issues
│    ├─── Supabase Connection Failures
│    ├─── Query Timeout Handling
│    ├─── Transaction Rollback
│    └─── Data Consistency Checks
│
└─── Chart Interpretation Errors
     ├─── Astro Engine API Failures
     ├─── Data Format Validation
     ├─── Cache Corruption Recovery
     └─── Interpretation Quality Checks
```

---

## 📊 Performance Metrics & Monitoring

### Key Performance Indicators

1. **WebSocket Connection Metrics**
   - Active connections count
   - Connection duration average
   - Message throughput per second
   - Error rate percentage

2. **Chart Interpretation Metrics**
   - Cache hit ratio
   - Interpretation generation time
   - OpenAI API response time
   - Database storage latency

3. **Assistant Performance Metrics**
   - Thread creation time
   - Assistant response time
   - Token usage per conversation
   - Session assignment efficiency

4. **System Resource Metrics**
   - Redis memory usage
   - Database connection pool utilization
   - CPU usage patterns
   - Memory consumption trends

### Monitoring Implementation

```
Monitoring Stack
│
├─── Application Metrics
│    ├─── Token usage tracking
│    ├─── Response time measurements
│    ├─── Error rate monitoring
│    └─── Cache performance metrics
│
├─── Infrastructure Metrics
│    ├─── Redis performance monitoring
│    ├─── Supabase connection health
│    ├─── OpenAI API status tracking
│    └─── System resource utilization
│
└─── Alert Systems
     ├─── High error rate alerts
     ├─── Performance degradation warnings
     ├─── Resource exhaustion notifications
     └─── Service unavailability alerts
```

---

This comprehensive visual documentation provides your team with clear, detailed flow diagrams that complement the main traceback document. Every function call, dependency, and data flow is visualized for easy understanding and debugging.
