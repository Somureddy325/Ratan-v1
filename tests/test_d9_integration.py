"""
Integration Tests for D9 (Navamsa) Chart Interpreter
Tests real database, AstroEngine, and end-to-end flows with actual user data
"""
import pytest
import asyncio
import logging
from app.services.mini_interpreters.d9_interpreter import D9MiniInterpreter
from app.services.supabase.users import UserService
from app.services.supabase.derived_charts import D9Db
from app.services.astro_engine.client import AstroEngineClient
from app.services.cache.redis_service import ChartCacheService

logger = logging.getLogger(__name__)

class TestD9InterpreterIntegration:
    """Integration tests with real services - database, AstroEngine, cache"""
    
    @pytest.mark.asyncio
    async def test_real_user_d9_interpretation_full_flow(self):
        """
        Test complete D9 interpretation flow with real user data
        This tests: UserService → birth data → AstroEngine → D9 chart → interpretation
        """
        # Use a real user ID from your test database
        test_user_id = "test_user_integration_001"  # Replace with actual test user ID
        
        print(f"\n=== INTEGRATION TEST: D9 Interpretation for User {test_user_id} ===")
        
        try:
            # Step 1: Verify user exists in database
            user_service = UserService()
            user_data = await user_service.get_user_by_id(test_user_id)
            
            if not user_data:
                pytest.skip(f"Test user {test_user_id} not found in database - skipping integration test")
            
            print(f"✓ User found: {user_data.get('full_name', 'Unknown')}")
            print(f"  Birth Date: {user_data.get('date_of_birth')}")
            print(f"  Birth Time: {user_data.get('time_of_birth')}")
            print(f"  Location: {user_data.get('latitude')}, {user_data.get('longitude')}")
            
            # Step 2: Clear any existing cache for clean test
            try:
                await ChartCacheService.delete_chart(test_user_id, "d9")
                await ChartCacheService.delete_chart(test_user_id, "d9_interpreted")
                print("✓ Cleared existing cache")
            except Exception as e:
                print(f"Cache clear failed (expected): {e}")
            
            # Step 3: Test D9 interpreter with real data
            interpreter = D9MiniInterpreter(test_user_id)
            
            print("\n--- Testing Data Retrieval Flow ---")
            
            # Test birth data retrieval
            birth_data = await interpreter._get_birth_data_from_user_profile()
            print(f"✓ Birth data retrieved: {list(birth_data.keys())}")
            
            # Validate birth data structure
            interpreter._validate_birth_data(birth_data)
            print("✓ Birth data validation passed")
            
            # Step 4: Test chart data retrieval (should hit AstroEngine)
            print("\n--- Testing Chart Generation ---")
            chart_data = await interpreter._get_d9_chart_data()
            
            assert chart_data, "Chart data should not be empty"
            print(f"✓ D9 chart generated with {len(chart_data.get('planetary_positions', {}))} planets")
            
            # Validate chart structure
            is_valid = interpreter._validate_d9_structure(chart_data)
            assert is_valid, "Generated chart should have valid structure"
            print("✓ Chart structure validation passed")
            
            # Step 5: Test interpretation generation
            print("\n--- Testing Interpretation Generation ---")
            interpretation = await interpreter.interpret()
            
            assert interpretation, "Interpretation should not be empty"
            assert len(interpretation) > 100, "Interpretation should be substantial"
            assert "D9" in interpretation or "Navamsa" in interpretation, "Should mention D9/Navamsa"
            
            print(f"✓ Interpretation generated: {len(interpretation)} characters")
            print(f"First 200 chars: {interpretation[:200]}...")
            
            # Step 6: Verify data was cached
            print("\n--- Testing Cache Persistence ---")
            cached_chart = await ChartCacheService.get_chart(test_user_id, "d9")
            assert cached_chart, "Chart should be cached after generation"
            print("✓ Chart data cached successfully")
            
            print("\n✅ INTEGRATION TEST PASSED - Full D9 flow working correctly")
            
        except Exception as e:
            print(f"\n❌ INTEGRATION TEST FAILED: {str(e)}")
            raise
    
    @pytest.mark.asyncio
    async def test_database_storage_and_retrieval(self):
        """
        Test D9 chart storage and retrieval from Supabase database
        """
        test_user_id = "test_user_db_001"
        
        print(f"\n=== DATABASE TEST: D9 Storage/Retrieval for User {test_user_id} ===")
        
        # Sample D9 chart data for testing
        test_chart_data = {
            "ascendant": {"sign": "Cancer", "degrees": "15° 30' 45.12\"", "house": 1},
            "planetary_positions": {
                "Sun": {"sign": "Leo", "degrees": "25° 15' 30.00\"", "house": 2},
                "Moon": {"sign": "Scorpio", "degrees": "12° 45' 20.50\"", "house": 5},
                "Mars": {"sign": "Aries", "degrees": "8° 22' 15.75\"", "house": 10},
                "Mercury": {"sign": "Virgo", "degrees": "18° 5' 40.25\"", "house": 3},
                "Jupiter": {"sign": "Sagittarius", "degrees": "22° 30' 0.00\"", "house": 6},
                "Venus": {"sign": "Libra", "degrees": "14° 18' 55.88\"", "house": 4},
                "Saturn": {"sign": "Capricorn", "degrees": "28° 45' 12.33\"", "house": 7}
            }
        }
        
        try:
            # Test storage
            d9_db = D9Db()
            storage_result = await d9_db.store_d9_chart(test_user_id, test_chart_data)
            assert storage_result, "Storage should succeed"
            print("✓ D9 chart stored in database")
            
            # Test retrieval
            retrieved_chart = await d9_db.get_d9_chart(test_user_id)
            assert retrieved_chart, "Retrieved chart should not be empty"
            
            # Validate retrieved data structure
            assert "ascendant" in retrieved_chart, "Should have ascendant"
            assert "planetary_positions" in retrieved_chart, "Should have planetary_positions"
            
            retrieved_planets = retrieved_chart.get("planetary_positions", {})
            assert len(retrieved_planets) >= 7, f"Should have at least 7 planets, got {len(retrieved_planets)}"
            
            print(f"✓ D9 chart retrieved: {len(retrieved_planets)} planets")
            print("✅ DATABASE TEST PASSED")
            
        except Exception as e:
            print(f"❌ DATABASE TEST FAILED: {str(e)}")
            raise
    
    @pytest.mark.asyncio
    async def test_astro_engine_direct_call(self):
        """
        Test direct AstroEngine API call for D9 chart generation
        """
        print(f"\n=== ASTRO ENGINE TEST: Direct D9 Generation ===")
        
        # Sample birth data for testing
        test_birth_data = {
            "user_name": "Integration Test User",
            "birth_date": "1990-06-15",
            "birth_time": "14:30:00",
            "latitude": "28.6139",  # Delhi coordinates
            "longitude": "77.2090",
            "timezone_offset": 5.5
        }
        
        try:
            # Test AstroEngine health first
            astro_client = AstroEngineClient()
            health_status = await astro_client.check_health()
            
            if not health_status:
                pytest.skip("AstroEngine not available - skipping integration test")
            
            print("✓ AstroEngine is healthy")
            
            # Test D9 chart generation
            d9_chart = await astro_client.generate_navamsa_chart(test_birth_data)
            
            assert d9_chart, "D9 chart should not be empty"
            print(f"✓ D9 chart generated from AstroEngine")
            
            # Validate response structure
            assert "planetary_positions" in d9_chart, "Should have planetary_positions"
            assert "ascendant" in d9_chart, "Should have ascendant"
            
            planets = d9_chart.get("planetary_positions", {})
            assert isinstance(planets, dict), "planetary_positions should be a dict"
            
            print(f"✓ Chart structure valid: {len(planets)} planets")
            
            # Test with D9 interpreter validation
            interpreter = D9MiniInterpreter("test_user")
            is_valid = interpreter._validate_d9_structure(d9_chart)
            assert is_valid, "Generated chart should pass D9 validation"
            
            print("✓ Chart passes D9 interpreter validation")
            print("✅ ASTRO ENGINE TEST PASSED")
            
        except Exception as e:
            print(f"❌ ASTRO ENGINE TEST FAILED: {str(e)}")
            raise
    
    @pytest.mark.asyncio
    async def test_cache_integration(self):
        """
        Test Redis cache integration for D9 charts
        """
        test_user_id = "test_user_cache_001"
        
        print(f"\n=== CACHE TEST: Redis Integration for User {test_user_id} ===")
        
        test_chart_data = {
            "ascendant": {"sign": "Leo", "degrees": "5° 12' 8.90\"", "house": 1},
            "planetary_positions": {
                "Sun": {"sign": "Leo", "degrees": "15° 30' 0.00\"", "house": 1},
                "Moon": {"sign": "Cancer", "degrees": "22° 45' 15.30\"", "house": 12}
            }
        }
        
        try:
            # Clear any existing cache
            await ChartCacheService.delete_chart(test_user_id, "d9")
            print("✓ Cache cleared")
            
            # Test cache miss
            cached_chart = await ChartCacheService.get_chart(test_user_id, "d9")
            assert cached_chart is None, "Should be cache miss initially"
            print("✓ Cache miss confirmed")
            
            # Test cache set
            await ChartCacheService.set_chart(test_user_id, "d9", test_chart_data)
            print("✓ Chart cached")
            
            # Test cache hit
            retrieved_chart = await ChartCacheService.get_chart(test_user_id, "d9")
            assert retrieved_chart is not None, "Should be cache hit"
            assert "ascendant" in retrieved_chart, "Should have ascendant"
            
            print("✓ Chart retrieved from cache")
            print("✅ CACHE TEST PASSED")
            
        except Exception as e:
            print(f"❌ CACHE TEST FAILED: {str(e)}")
            raise
    
    @pytest.mark.asyncio
    async def test_error_handling_with_invalid_user(self):
        """
        Test error handling with non-existent user ID
        """
        invalid_user_id = "non_existent_user_999"
        
        print(f"\n=== ERROR HANDLING TEST: Invalid User {invalid_user_id} ===")
        
        try:
            interpreter = D9MiniInterpreter(invalid_user_id)
            
            # This should handle the error gracefully
            interpretation = await interpreter.interpret()
            
            # Should return a graceful error message, not crash
            assert interpretation, "Should return some response"
            assert "apologize" in interpretation.lower(), "Should be an apology message"
            
            print("✓ Graceful error handling confirmed")
            print(f"Error message: {interpretation[:100]}...")
            print("✅ ERROR HANDLING TEST PASSED")
            
        except Exception as e:
            print(f"❌ ERROR HANDLING TEST FAILED: {str(e)}")
            raise


# Helper function to run integration tests manually
async def run_integration_tests():
    """Run all integration tests manually"""
    test_class = TestD9InterpreterIntegration()
    
    tests = [
        test_class.test_astro_engine_direct_call,
        test_class.test_cache_integration,
        test_class.test_database_storage_and_retrieval,
        test_class.test_error_handling_with_invalid_user,
        # test_class.test_real_user_d9_interpretation_full_flow,  # Requires real user
    ]
    
    print("🚀 Running D9 Integration Tests...")
    
    for test in tests:
        try:
            await test()
        except Exception as e:
            print(f"Test {test.__name__} failed: {e}")
    
    print("🏁 Integration tests completed")


if __name__ == "__main__":
    # Run integration tests directly
    asyncio.run(run_integration_tests())
