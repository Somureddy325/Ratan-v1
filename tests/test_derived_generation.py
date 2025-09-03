import pytest
from app.services.astro_engine.client import get_astro_engine_client
from app.services.supabase.derived import DerivedChartDB

@pytest.mark.asyncio
async def test_individual_chart_generation():
    """Test each chart generation method individually"""
    
    chart_input = {
        "user_name": "Test User",
        "birth_date": "1990-01-01",
        "birth_time": "12:00:00",
        "latitude": "28.6139",
        "longitude": "77.2090",
        "timezone_offset": 5.5
    }
    
    client = get_astro_engine_client()
    
    # Test each chart type
    results = {}
    for code in DerivedChartDB.FIXED_CHART_CODES:
        print(f"\nTesting {code} generation...")
        
        method_map = {
            'MOON': client.generate_moon_chart,
            'BHAVA': client.generate_bhava_chart,
            'D-10': client.generate_d10_chart,
            'D-9': client.generate_navamsa_chart,
            'D-2': client.generate_d2_chart,
            'D-4': client.generate_d4_chart,
            'D-3': client.generate_d3_chart,
            'D-12': client.generate_d12_chart,
            'D-27': client.generate_d27_chart,
            'D-30': client.generate_d30_chart
        }
        
        try:
            method = method_map.get(code)
            if method:
                result = await method(chart_input)
                results[code] = "SUCCESS" if result else "EMPTY"
                print(f"  {code}: SUCCESS - Got data")
            else:
                results[code] = "NO_METHOD"
                print(f"  {code}: NO METHOD DEFINED")
        except Exception as e:
            results[code] = f"ERROR: {str(e)}"
            print(f"  {code}: ERROR - {str(e)}")
    
    print("\n\nSummary:")
    for code, status in results.items():
        print(f"  {code}: {status}")
    
    # Show which ones succeeded
    successful = [code for code, status in results.items() if status == "SUCCESS"]
    print(f"\nSuccessful charts ({len(successful)}): {successful}")
    
    failed = [code for code, status in results.items() if "ERROR" in status]
    print(f"Failed charts ({len(failed)}): {failed}")