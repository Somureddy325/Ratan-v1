import pytest
import asyncio
from app.services.astro_engine.derived_chart import DerivedChartService



# Example birth_data for testing; user will provide user_id and real data if needed.
test_birth_data = {
    "user_name": "Somasekhar reddy irikireddy",
    "birth_date": "1990-01-01",
    "birth_time": "12:00:00",
    "latitude": 28.6139,
    "longitude": 77.2090,
    "timezone_offset": 5.5
}

@pytest.mark.asyncio
async def test_generate_all_charts():
    service = DerivedChartService()
    charts = await service.generate_all_charts(test_birth_data)
    print("Generated all charts:", charts)
    assert isinstance(charts, dict)
    # Should have all four chart codes as keys
    for code in ["MOON", "BHAVA", "D-9", "D-10", "D-2", "D-4", "D-3", "D-12", "D-27", "D-30"]:
        assert code in charts
        # Each chart should be a dict or None (if API fails)
        assert charts[code] is None or isinstance(charts[code], dict)

@pytest.mark.asyncio
async def test_generate_missing_charts():
    service = DerivedChartService()
    missing_codes = ["MOON", "D-9"]
    charts = await service.generate_missing_charts(test_birth_data, missing_codes)
    print(f"Generated missing charts ({missing_codes}):", charts)
    assert isinstance(charts, dict)
    for code in missing_codes:
        assert code in charts
        assert charts[code] is None or isinstance(charts[code], dict)

# Add more tests as needed, e.g., for error handling, missing fields, etc.
