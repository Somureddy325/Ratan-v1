-- =================================================================
-- INTERPRETED CHARTS TABLE SCHEMA
-- Step 1: Database Schema Creation for Interpreted Chart Storage
-- =================================================================

-- Drop table if exists (for development/testing)
-- DROP TABLE IF EXISTS interpreted_charts;

-- Create interpreted_charts table
CREATE TABLE interpreted_charts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    chart_type VARCHAR(50) NOT NULL,           -- 'natal', 'd9', 'd10', 'd2', 'd3', 'd4', 'd7', 'd12', 'd27', 'd30', 'moon', 'bhava', 'dasha', 'astakavarga', 'transit'
    chart_subtype VARCHAR(50),                 -- For future use (e.g., 'vimshottari', 'chara', etc. for dashas)
    interpreter_version VARCHAR(20) DEFAULT '1.0', -- Track interpreter version for data migration
    
    -- Core interpreted data
    interpretation_data JSONB NOT NULL,       -- Full interpretation response from OpenAI
    summary TEXT,                            -- Brief summary/title for quick display
    confidence_score DECIMAL(3,2),           -- Optional confidence score (0.00-1.00)
    
    -- Metadata for optimization
    token_count INTEGER,                     -- Track token usage for optimization
    processing_time_ms INTEGER,              -- Track processing time
    llm_model VARCHAR(50),                   -- Track which model was used
    
    -- Audit fields
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Indexes for performance
    CONSTRAINT fk_interpreted_charts_user_id 
        FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    
    -- Ensure uniqueness per user per chart type (latest interpretation)
    CONSTRAINT unique_user_chart_type 
        UNIQUE (user_id, chart_type, chart_subtype)
);

-- Create indexes for optimal query performance
CREATE INDEX idx_interpreted_charts_user_id ON interpreted_charts (user_id);
CREATE INDEX idx_interpreted_charts_chart_type ON interpreted_charts (chart_type);
CREATE INDEX idx_interpreted_charts_user_chart ON interpreted_charts (user_id, chart_type);
CREATE INDEX idx_interpreted_charts_created_at ON interpreted_charts (created_at DESC);

-- Create updated_at trigger for automatic timestamp updates
CREATE OR REPLACE FUNCTION update_interpreted_charts_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_interpreted_charts_updated_at
    BEFORE UPDATE ON interpreted_charts
    FOR EACH ROW
    EXECUTE FUNCTION update_interpreted_charts_updated_at();

-- =================================================================
-- SAMPLE DATA STRUCTURE FOR REFERENCE
-- =================================================================

-- Example interpretation_data JSONB structure:
/*
{
  "primary_analysis": "Core interpretation text...",
  "key_insights": [
    "Insight 1",
    "Insight 2"
  ],
  "planetary_influences": {
    "jupiter": "Strong positive influence...",
    "saturn": "Challenging aspects..."
  },
  "recommendations": [
    "Recommendation 1",
    "Recommendation 2"
  ],
  "metadata": {
    "timestamp": "2025-08-03T10:30:00Z",
    "chart_specifics": "Additional chart-specific data"
  }
}
*/

-- =================================================================
-- MIGRATION NOTES
-- =================================================================

-- This table replaces the need to store interpretation data in:
-- 1. natal_charts.interpretation field
-- 2. transit_charts.interpretation field  
-- 3. derived_charts interpretation fields (if any)

-- Benefits:
-- 1. Centralized interpretation storage
-- 2. Version tracking for interpretations
-- 3. Performance metrics tracking
-- 4. Flexible JSONB structure for different chart types
-- 5. Unique constraint prevents duplicate interpretations
-- 6. Cascade delete maintains data integrity
