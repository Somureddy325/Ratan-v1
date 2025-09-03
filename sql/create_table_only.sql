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
