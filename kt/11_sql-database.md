# SQL Directory Documentation

## Overview

The `sql/` directory contains database schema definitions, migration scripts, and database optimization files for the Astro Ratan application. These SQL files define the structure for storing interpreted astrological chart data in Supabase PostgreSQL.

## Directory Structure

```
sql/
├── create_table_only.sql           # Core table creation script
├── create_indexes.sql              # Database performance indexes
├── create_trigger.sql              # Automatic timestamp triggers
└── interpreted_charts_schema.sql   # Complete schema with documentation
```

## Database Schema Overview

### Core Entity: interpreted_charts

The primary table stores AI-interpreted astrological chart data with optimized structure for high-performance retrieval and caching.

```sql
CREATE TABLE interpreted_charts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    chart_type VARCHAR(50) NOT NULL,
    chart_subtype VARCHAR(50),
    interpreter_version VARCHAR(20) DEFAULT '1.0',
    interpretation_data JSONB NOT NULL,
    summary TEXT,
    confidence_score DECIMAL(3,2),
    token_count INTEGER,
    processing_time_ms INTEGER,
    llm_model VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

## File Specifications

### 1. create_table_only.sql

#### Purpose
Clean table creation script without indexes or triggers for initial database setup.

#### Contents
```sql
-- Create interpreted_charts table
CREATE TABLE interpreted_charts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    chart_type VARCHAR(50) NOT NULL,
    chart_subtype VARCHAR(50),
    interpreter_version VARCHAR(20) DEFAULT '1.0',
    interpretation_data JSONB NOT NULL,
    summary TEXT,
    confidence_score DECIMAL(3,2),
    token_count INTEGER,
    processing_time_ms INTEGER,
    llm_model VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    CONSTRAINT fk_interpreted_charts_user_id 
        FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    CONSTRAINT unique_user_chart_type 
        UNIQUE (user_id, chart_type, chart_subtype)
);
```

#### Usage Context
- Initial database schema deployment
- Development environment setup
- Clean table recreation scenarios
- Database migration baseline

### 2. create_indexes.sql

#### Purpose
Performance optimization indexes for efficient data retrieval patterns.

#### Index Strategy
```sql
-- Core performance indexes
CREATE INDEX idx_interpreted_charts_user_id ON interpreted_charts (user_id);
CREATE INDEX idx_interpreted_charts_chart_type ON interpreted_charts (chart_type);
CREATE INDEX idx_interpreted_charts_user_chart ON interpreted_charts (user_id, chart_type);
CREATE INDEX idx_interpreted_charts_created_at ON interpreted_charts (created_at DESC);
```

#### Query Optimization Patterns

**User-specific Chart Retrieval**:
```sql
-- Optimized by idx_interpreted_charts_user_id
SELECT * FROM interpreted_charts WHERE user_id = $1;

-- Optimized by idx_interpreted_charts_user_chart
SELECT * FROM interpreted_charts 
WHERE user_id = $1 AND chart_type = $2;
```

**Chart Type Analytics**:
```sql
-- Optimized by idx_interpreted_charts_chart_type
SELECT chart_type, COUNT(*) 
FROM interpreted_charts 
GROUP BY chart_type;
```

**Temporal Queries**:
```sql
-- Optimized by idx_interpreted_charts_created_at
SELECT * FROM interpreted_charts 
ORDER BY created_at DESC 
LIMIT 100;
```

#### Index Performance Characteristics
- **B-tree indexes**: Optimal for equality and range queries
- **Composite indexes**: Reduce index scan overhead
- **Descending order**: Optimized for recent-first ordering

### 3. create_trigger.sql

#### Purpose
Automatic timestamp maintenance for data audit and versioning.

#### Trigger Implementation
```sql
-- Automatic updated_at timestamp function
CREATE OR REPLACE FUNCTION update_interpreted_charts_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger attachment
CREATE TRIGGER trigger_interpreted_charts_updated_at
    BEFORE UPDATE ON interpreted_charts
    FOR EACH ROW
    EXECUTE FUNCTION update_interpreted_charts_updated_at();
```

#### Behavioral Characteristics
- **Automatic execution**: Triggers on every UPDATE operation
- **Before trigger**: Modifies data before storage
- **Row-level trigger**: Executes once per affected row
- **Immutable function**: Consistent behavior across calls

### 4. interpreted_charts_schema.sql

#### Purpose
Complete schema definition with comprehensive documentation and all related database objects.

#### Schema Components

**Table Definition**:
- Primary key with UUID generation
- Foreign key relationships with users table
- Unique constraints for data integrity
- JSONB storage for flexible interpretation data

**Field Specifications**:

```sql
-- Identity and relationships
id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
user_id UUID NOT NULL,

-- Chart classification
chart_type VARCHAR(50) NOT NULL,           -- 'natal', 'd9', 'd10', etc.
chart_subtype VARCHAR(50),                 -- Future extensibility

-- Version tracking
interpreter_version VARCHAR(20) DEFAULT '1.0',

-- Core data
interpretation_data JSONB NOT NULL,        -- AI interpretation response
summary TEXT,                             -- Brief summary for quick display

-- Quality metrics
confidence_score DECIMAL(3,2),            -- 0.00-1.00 confidence range
token_count INTEGER,                      -- OpenAI token usage tracking
processing_time_ms INTEGER,               -- Performance monitoring
llm_model VARCHAR(50),                    -- Model version tracking

-- Audit trail
created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
```

**Constraints and Relationships**:
```sql
-- Foreign key to users table
CONSTRAINT fk_interpreted_charts_user_id 
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,

-- Unique interpretation per user per chart type
CONSTRAINT unique_user_chart_type 
    UNIQUE (user_id, chart_type, chart_subtype)
```

## Data Model Design

### 1. Chart Type Classification

#### Supported Chart Types
```sql
-- Main chart types stored in chart_type field
CHART_TYPES = [
    'natal',        -- Birth chart
    'd9',           -- Navamsa (9th divisional)
    'd10',          -- Dasamsa (10th divisional)
    'd2',           -- Hora (2nd divisional)
    'd3',           -- Drekkana (3rd divisional)
    'd4',           -- Chaturthamsa (4th divisional)
    'd7',           -- Saptamsa (7th divisional)
    'd12',          -- Dwadasamsa (12th divisional)
    'd27',          -- Bhamsa (27th divisional)
    'd30',          -- Trimsamsa (30th divisional)
    'moon',         -- Moon chart
    'bhava',        -- House chart
    'dasha',        -- Planetary periods
    'astakavarga',  -- Ashtakavarga scoring
    'transit'       -- Current planetary transits
]
```

#### Chart Subtype Usage
```sql
-- Examples of chart_subtype values
INSERT INTO interpreted_charts (user_id, chart_type, chart_subtype, interpretation_data)
VALUES 
    ('user123', 'dasha', 'vimshottari', '{"interpretation": "..."}'),
    ('user123', 'dasha', 'chara', '{"interpretation": "..."}'),
    ('user123', 'transit', 'daily', '{"interpretation": "..."}'),
    ('user123', 'transit', 'monthly', '{"interpretation": "..."}');
```

### 2. JSONB Data Structure

#### Interpretation Data Schema
```json
{
    "interpretation": {
        "overview": "High-level interpretation summary",
        "detailed_analysis": {
            "strengths": ["strength1", "strength2"],
            "challenges": ["challenge1", "challenge2"],
            "opportunities": ["opportunity1", "opportunity2"]
        },
        "planetary_insights": {
            "Sun": "Sun position interpretation",
            "Moon": "Moon position interpretation",
            "Mars": "Mars position interpretation"
        },
        "house_analysis": {
            "1st_house": "First house significance",
            "7th_house": "Seventh house relationships"
        },
        "recommendations": [
            "Specific recommendation 1",
            "Specific recommendation 2"
        ]
    },
    "metadata": {
        "generated_at": "2024-01-15T10:30:00Z",
        "model_version": "gpt-4-1106-preview",
        "prompt_version": "v2.1",
        "confidence_indicators": {
            "planetary_positions": 0.95,
            "house_interpretations": 0.88,
            "overall_reading": 0.91
        }
    }
}
```

### 3. Performance Optimization

#### Query Performance Patterns
```sql
-- Most common query: User's chart by type
EXPLAIN ANALYZE
SELECT interpretation_data 
FROM interpreted_charts 
WHERE user_id = 'uuid' AND chart_type = 'natal';

-- Expected: Index scan on idx_interpreted_charts_user_chart
-- Time: < 5ms for individual user queries

-- Chart type popularity analytics
EXPLAIN ANALYZE
SELECT chart_type, COUNT(*), AVG(processing_time_ms)
FROM interpreted_charts 
GROUP BY chart_type;

-- Expected: Index scan on idx_interpreted_charts_chart_type
-- Time: < 50ms for full table aggregation
```

#### Storage Optimization
```sql
-- JSONB compression and indexing
CREATE INDEX idx_interpreted_charts_jsonb_gin 
ON interpreted_charts USING GIN (interpretation_data);

-- Enable JSONB path queries
SELECT * FROM interpreted_charts 
WHERE interpretation_data->'metadata'->>'model_version' = 'gpt-4-1106-preview';
```

## Database Operations

### 1. Data Insertion Patterns

#### Upsert Operations
```sql
-- Insert or update interpretation (handles uniqueness constraint)
INSERT INTO interpreted_charts (
    user_id, chart_type, chart_subtype, 
    interpretation_data, summary, 
    token_count, processing_time_ms, llm_model
) VALUES (
    $1, $2, $3, $4, $5, $6, $7, $8
)
ON CONFLICT (user_id, chart_type, chart_subtype) 
DO UPDATE SET
    interpretation_data = EXCLUDED.interpretation_data,
    summary = EXCLUDED.summary,
    token_count = EXCLUDED.token_count,
    processing_time_ms = EXCLUDED.processing_time_ms,
    llm_model = EXCLUDED.llm_model,
    updated_at = NOW();
```

#### Batch Operations
```sql
-- Efficient batch insertion for multiple chart types
WITH chart_data AS (
    SELECT unnest($1::uuid[]) AS user_id,
           unnest($2::varchar[]) AS chart_type,
           unnest($3::jsonb[]) AS interpretation_data
)
INSERT INTO interpreted_charts (user_id, chart_type, interpretation_data)
SELECT user_id, chart_type, interpretation_data FROM chart_data
ON CONFLICT (user_id, chart_type) DO NOTHING;
```

### 2. Data Retrieval Patterns

#### User Dashboard Queries
```sql
-- Get all interpreted charts for user dashboard
SELECT 
    chart_type,
    chart_subtype,
    summary,
    created_at,
    processing_time_ms
FROM interpreted_charts 
WHERE user_id = $1 
ORDER BY created_at DESC;
```

#### Specific Chart Retrieval
```sql
-- Get detailed interpretation for specific chart
SELECT 
    interpretation_data,
    confidence_score,
    llm_model,
    created_at
FROM interpreted_charts 
WHERE user_id = $1 AND chart_type = $2 AND chart_subtype = $3;
```

### 3. Analytics and Monitoring

#### Usage Analytics
```sql
-- Chart type popularity and performance metrics
SELECT 
    chart_type,
    COUNT(*) as total_interpretations,
    AVG(processing_time_ms) as avg_processing_time,
    AVG(token_count) as avg_token_usage,
    MAX(created_at) as last_generated
FROM interpreted_charts 
GROUP BY chart_type
ORDER BY total_interpretations DESC;
```

#### Model Performance Tracking
```sql
-- Track LLM model performance over time
SELECT 
    llm_model,
    DATE_TRUNC('day', created_at) as date,
    COUNT(*) as interpretations_generated,
    AVG(processing_time_ms) as avg_processing_time,
    AVG(token_count) as avg_tokens
FROM interpreted_charts 
WHERE created_at >= NOW() - INTERVAL '30 days'
GROUP BY llm_model, DATE_TRUNC('day', created_at)
ORDER BY date DESC;
```

## Migration and Maintenance

### 1. Schema Evolution

#### Version Migration Pattern
```sql
-- Add new columns for enhanced features
ALTER TABLE interpreted_charts 
ADD COLUMN IF NOT EXISTS language VARCHAR(10) DEFAULT 'en',
ADD COLUMN IF NOT EXISTS interpretation_style VARCHAR(20) DEFAULT 'detailed';

-- Update interpreter version for new features
UPDATE interpreted_charts 
SET interpreter_version = '1.1' 
WHERE interpreter_version = '1.0';
```

#### Backward Compatibility
```sql
-- Maintain compatibility while adding features
CREATE OR REPLACE VIEW interpreted_charts_v1 AS
SELECT 
    id, user_id, chart_type, chart_subtype,
    interpretation_data, summary, created_at, updated_at
FROM interpreted_charts;
```

### 2. Data Cleanup

#### Orphaned Data Cleanup
```sql
-- Remove interpretations for deleted users
DELETE FROM interpreted_charts 
WHERE user_id NOT IN (SELECT user_id FROM users);

-- Archive old interpretations
CREATE TABLE interpreted_charts_archive AS
SELECT * FROM interpreted_charts 
WHERE created_at < NOW() - INTERVAL '1 year';

DELETE FROM interpreted_charts 
WHERE created_at < NOW() - INTERVAL '1 year';
```

### 3. Performance Maintenance

#### Index Maintenance
```sql
-- Rebuild indexes for optimal performance
REINDEX INDEX idx_interpreted_charts_user_id;
REINDEX INDEX idx_interpreted_charts_user_chart;

-- Analyze table statistics for query planner
ANALYZE interpreted_charts;
```

#### Storage Optimization
```sql
-- Vacuum and analyze for storage efficiency
VACUUM ANALYZE interpreted_charts;

-- Check table bloat and storage usage
SELECT 
    schemaname, tablename, 
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size,
    pg_size_pretty(pg_relation_size(schemaname||'.'||tablename)) as table_size,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename) - pg_relation_size(schemaname||'.'||tablename)) as index_size
FROM pg_tables 
WHERE tablename = 'interpreted_charts';
```

## Security and Access Control

### 1. Row Level Security (RLS)
```sql
-- Enable RLS for user data isolation
ALTER TABLE interpreted_charts ENABLE ROW LEVEL SECURITY;

-- Users can only access their own interpretations
CREATE POLICY interpreted_charts_user_isolation 
ON interpreted_charts FOR ALL 
USING (user_id = auth.uid());
```

### 2. Data Encryption
```sql
-- Sensitive data encryption (if required)
-- Note: JSONB interpretation_data may contain personal insights
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Example: Encrypt sensitive summary field
ALTER TABLE interpreted_charts 
ADD COLUMN encrypted_summary BYTEA;

-- Encryption functions for application layer
CREATE OR REPLACE FUNCTION encrypt_summary(summary_text TEXT, key_text TEXT)
RETURNS BYTEA AS $$
BEGIN
    RETURN pgp_sym_encrypt(summary_text, key_text);
END;
$$ LANGUAGE plpgsql;
```

This SQL directory provides the complete database foundation for storing and retrieving interpreted astrological chart data with optimal performance, security, and maintainability.
