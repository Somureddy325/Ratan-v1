-- Create trigger for automatic updated_at timestamp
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
