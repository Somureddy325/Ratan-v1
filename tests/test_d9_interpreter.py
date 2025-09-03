"""
Test for D9 (Navamsa) Chart Interpreter
Validates the correct data structure handling and graceful error responses
"""
import pytest
from unittest.mock import AsyncMock, Mock, patch
from app.services.mini_interpreters.d9_interpreter import D9MiniInterpreter


# Sample D9 chart data matching AstroEngine format
SAMPLE_D9_CHART_DATA = {
    "ascendant": {
        "sign": "Cancer",
        "degrees": "15° 30' 45.12\"",
        "house": 1
    },
    "planetary_positions": {
        "Sun": {
            "sign": "Leo",
            "degrees": "25° 15' 30.00\"",
            "house": 2,
            "nakshatra": "Purva Phalguni",
            "pada": 1,
            "retrograde": ""
        },
        "Moon": {
            "sign": "Scorpio",
            "degrees": "12° 45' 20.50\"",
            "house": 5,
            "nakshatra": "Anuradha",
            "pada": 3,
            "retrograde": ""
        },
        "Mars": {
            "sign": "Aries",
            "degrees": "8° 22' 15.75\"",
            "house": 10,
            "nakshatra": "Ashwini",
            "pada": 2,
            "retrograde": ""
        },
        "Mercury": {
            "sign": "Virgo",
            "degrees": "18° 5' 40.25\"",
            "house": 3,
            "nakshatra": "Hasta",
            "pada": 4,
            "retrograde": "R"
        },
        "Jupiter": {
            "sign": "Sagittarius",
            "degrees": "22° 30' 0.00\"",
            "house": 6,
            "nakshatra": "Purva Ashadha",
            "pada": 1,
            "retrograde": ""
        },
        "Venus": {
            "sign": "Libra",
            "degrees": "14° 18' 55.88\"",
            "house": 4,
            "nakshatra": "Swati",
            "pada": 2,
            "retrograde": ""
        },
        "Saturn": {
            "sign": "Capricorn",
            "degrees": "28° 45' 12.33\"",
            "house": 7,
            "nakshatra": "Dhanishta",
            "pada": 4,
            "retrograde": "R"
        },
        "Rahu": {
            "sign": "Gemini",
            "degrees": "5° 12' 8.90\"",
            "house": 12,
            "nakshatra": "Mrigasira",
            "pada": 3,
            "retrograde": ""
        },
        "Ketu": {
            "sign": "Sagittarius",
            "degrees": "5° 12' 8.90\"",
            "house": 6,
            "nakshatra": "Mula",
            "pada": 1,
            "retrograde": ""
        }
    },
    "houses": {
        "House 1": {"sign": "Cancer", "start_longitude": "0° 0' 0.00\""},
        "House 2": {"sign": "Leo", "start_longitude": "30° 0' 0.00\""},
        "House 3": {"sign": "Virgo", "start_longitude": "60° 0' 0.00\""},
        "House 4": {"sign": "Libra", "start_longitude": "90° 0' 0.00\""},
        "House 5": {"sign": "Scorpio", "start_longitude": "120° 0' 0.00\""},
        "House 6": {"sign": "Sagittarius", "start_longitude": "150° 0' 0.00\""},
        "House 7": {"sign": "Capricorn", "start_longitude": "180° 0' 0.00\""},
        "House 8": {"sign": "Aquarius", "start_longitude": "210° 0' 0.00\""},
        "House 9": {"sign": "Pisces", "start_longitude": "240° 0' 0.00\""},
        "House 10": {"sign": "Aries", "start_longitude": "270° 0' 0.00\""},
        "House 11": {"sign": "Taurus", "start_longitude": "300° 0' 0.00\""},
        "House 12": {"sign": "Gemini", "start_longitude": "330° 0' 0.00\""}
    }
}

INVALID_D9_DATA = {
    "ascendant": {"sign": "Cancer"},  # Missing degrees
    "planetary_positions": []  # Should be dict, not list
}

EMPTY_D9_DATA = {}


class TestD9Interpreter:
    """Test D9 interpreter with various data scenarios"""
    
    @pytest.mark.asyncio
    async def test_validate_d9_structure_valid_data(self):
        """Test validation with correct D9 data structure"""
        interpreter = D9MiniInterpreter("test_user", chart_data=SAMPLE_D9_CHART_DATA)
        assert interpreter._validate_d9_structure(SAMPLE_D9_CHART_DATA) == True
    
    @pytest.mark.asyncio 
    async def test_validate_d9_structure_invalid_data(self):
        """Test validation with invalid D9 data structure"""
        interpreter = D9MiniInterpreter("test_user")
        assert interpreter._validate_d9_structure(INVALID_D9_DATA) == False
    
    @pytest.mark.asyncio
    async def test_validate_d9_structure_empty_data(self):
        """Test validation with empty data"""
        interpreter = D9MiniInterpreter("test_user")
        assert interpreter._validate_d9_structure(EMPTY_D9_DATA) == False
    
    @pytest.mark.asyncio
    async def test_get_no_data_response(self):
        """Test graceful response for missing chart data"""
        interpreter = D9MiniInterpreter("test_user")
        response = interpreter._get_no_data_response()
        assert "D9 (Navamsa) chart" in response
        assert "marriage compatibility" in response
        assert "Complete birth details" in response
    
    @pytest.mark.asyncio
    async def test_get_invalid_data_response(self):
        """Test graceful response for invalid chart data"""
        interpreter = D9MiniInterpreter("test_user")
        response = interpreter._get_invalid_data_response()
        assert "D9 (Navamsa) chart data structure" in response
        assert "precise planetary positions" in response
    
    @pytest.mark.asyncio
    async def test_interpret_with_valid_chart_data(self):
        """Test interpretation with valid chart data"""
        with patch('app.services.mini_interpreters.d9_interpreter.build_d9_prompt') as mock_prompt, \
             patch('app.services.mini_interpreters.d9_interpreter.build_system_prompt') as mock_system, \
             patch('app.services.mini_interpreters.d9_interpreter.call_gpt4o_mini') as mock_llm:
            
            # Mock the LLM response
            mock_prompt.return_value = "Test D9 prompt"
            mock_system.return_value = "System prompt"
            mock_llm.return_value = "Mock D9 interpretation about marriage and spouse characteristics"
            
            interpreter = D9MiniInterpreter("test_user", chart_data=SAMPLE_D9_CHART_DATA)
            
            # Mock caching methods
            interpreter._get_cached_interpretation = AsyncMock(return_value=None)
            interpreter._cache_d9_interpretation = AsyncMock()
            
            result = await interpreter.interpret()
            
            assert "Mock D9 interpretation" in result
            mock_llm.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_interpret_with_empty_chart_data(self):
        """Test interpretation gracefully handles empty chart data"""
        interpreter = D9MiniInterpreter("test_user")
        
        # Mock data retrieval to return empty data
        interpreter._get_d9_chart_data = AsyncMock(return_value={})
        interpreter._get_cached_interpretation = AsyncMock(return_value=None)
        
        result = await interpreter.interpret()
        
        assert "don't currently have access" in result
        assert "D9 (Navamsa) chart" in result
    
    @pytest.mark.asyncio
    async def test_interpret_with_invalid_chart_data(self):
        """Test interpretation gracefully handles invalid chart structure"""
        interpreter = D9MiniInterpreter("test_user")
        
        # Mock data retrieval to return invalid data
        interpreter._get_d9_chart_data = AsyncMock(return_value=INVALID_D9_DATA)
        interpreter._get_cached_interpretation = AsyncMock(return_value=None)
        
        result = await interpreter.interpret()
        
        assert "issue with your D9" in result
        assert "chart data structure" in result
    
    @pytest.mark.asyncio
    async def test_validate_birth_data_valid(self):
        """Test birth data validation with valid data"""
        interpreter = D9MiniInterpreter("test_user")
        valid_birth_data = {
            "user_name": "Test User",
            "birth_date": "1990-01-01",
            "birth_time": "12:00:00",
            "latitude": 28.6139,
            "longitude": 77.2090,
            "timezone_offset": 5.5
        }
        
        # Should not raise exception
        interpreter._validate_birth_data(valid_birth_data)
    
    @pytest.mark.asyncio
    async def test_validate_birth_data_missing_fields(self):
        """Test birth data validation with missing fields"""
        interpreter = D9MiniInterpreter("test_user")
        invalid_birth_data = {
            "user_name": "Test User",
            "birth_date": "1990-01-01"
            # Missing required fields
        }
        
        with pytest.raises(ValueError, match="Missing required birth data field"):
            interpreter._validate_birth_data(invalid_birth_data)
    
    @pytest.mark.asyncio
    async def test_validate_birth_data_invalid_coordinates(self):
        """Test birth data validation with invalid coordinates"""
        interpreter = D9MiniInterpreter("test_user")
        invalid_birth_data = {
            "user_name": "Test User",
            "birth_date": "1990-01-01",
            "birth_time": "12:00:00",
            "latitude": 91.0,  # Invalid latitude
            "longitude": 77.2090,
            "timezone_offset": 5.5
        }
        
        with pytest.raises(ValueError, match="Invalid latitude"):
            interpreter._validate_birth_data(invalid_birth_data)


if __name__ == "__main__":
    pytest.main([__file__])
