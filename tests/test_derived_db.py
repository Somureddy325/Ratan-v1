import pytest
from app.services.supabase.derived import DerivedChartDB


@pytest.mark.asyncio
async def test_get_all_fixed_derived_charts():
    """Test fetching all fixed derived charts for a user"""
    test_user_id = "4bb66ab8-a7c2-4859-b4b2-ce088fe54105"
    
    result = await DerivedChartDB().get_all_fixed_derived_charts(test_user_id)
    
    assert result is not None, "No data returned"
    assert isinstance(result, dict), "Chart data should be a dictionary"
    
    # Check that all expected chart codes are present
    expected_codes = DerivedChartDB.FIXED_CHART_CODES
    for code in expected_codes:
        assert code in result, f"Chart code {code} not found in result"
        print(f"Chart {code}: {'Found' if result[code] else 'None'}")
    
    # Print summary
    charts_found = sum(1 for v in result.values() if v is not None)
    print(f"\n✅ Fetched {charts_found}/{len(expected_codes)} charts for user {test_user_id}")
    
    # Print individual chart details if needed
    if result.get("D-2"):
        print(f"\nD-2 chart data: {result['D-2']}")


@pytest.mark.asyncio
async def test_get_specific_chart():
    """Test fetching a specific chart (D-2) from all charts"""
    test_user_id = "4bb66ab8-a7c2-4859-b4b2-ce088fe54105"
    
    result = await DerivedChartDB().get_all_fixed_derived_charts(test_user_id)
    
    # Check D-2 chart specifically
    d2_chart = result.get("D-2")
    if d2_chart:
        print(f"✅ D-2 chart found: {d2_chart}")
        assert isinstance(d2_chart, dict), "D-2 chart should be a dictionary"
    else:
        print("⚠️  D-2 chart not found in database")


@pytest.mark.asyncio
async def test_missing_user_charts():
    """Test behavior when user has no charts"""
    non_existent_user_id = "00000000-0000-0000-0000-000000000000"
    
    from app.core.errors import NotFoundError
    
    with pytest.raises(NotFoundError) as exc_info:
        await DerivedChartDB().get_all_fixed_derived_charts(non_existent_user_id)
    
    assert "No valid derived charts found" in str(exc_info.value)