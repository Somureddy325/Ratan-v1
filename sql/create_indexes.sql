-- Create indexes for interpreted_charts table
CREATE INDEX idx_interpreted_charts_user_id ON interpreted_charts (user_id);
CREATE INDEX idx_interpreted_charts_chart_type ON interpreted_charts (chart_type);
CREATE INDEX idx_interpreted_charts_user_chart ON interpreted_charts (user_id, chart_type);
CREATE INDEX idx_interpreted_charts_created_at ON interpreted_charts (created_at DESC);
