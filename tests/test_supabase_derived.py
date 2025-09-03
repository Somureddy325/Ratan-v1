import pytest
from app.services.supabase.derived import DerivedChartDB



@pytest.mark.asyncio
async def test_get_all_fixed_derived_charts_real_db():
    # Use real values that exist in your database
    test_user_id = "6a26ebee-ae33-4c6a-bb8d-8c422c890ec9"
    derived_db = DerivedChartDB()
    result = await derived_db.get_all_fixed_derived_charts(test_user_id)
    print(f"Fetched all fixed derived charts for user_id={test_user_id}:")
    for code in derived_db.FIXED_CHART_CODES:
        print(f"  {code}: {result[code]}")
    # Assert the result is a dict with all expected keys
    assert set(result.keys()) == set(derived_db.FIXED_CHART_CODES)
    # Optionally, assert at least one chart is present
    # assert any(result[code] is not None for code in derived_db.FIXED_CHART_CODES)