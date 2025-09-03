import pytest
from app.services.astro_engine.dasha import get_dasha_service

@pytest.mark.asyncio
async def test_generate_dashas():
    # Birth data for testing
    birth_data = {
        "user_name": "Somasekhar reddy irikireddy",
        "birth_date": "2001-01-28",
        "birth_time": "17:10:30",
        "latitude": "14.422232",
        "longitude": "78.226341",
        "timezone_offset": 5.5
    }

    # Get the DashaService instance
    dasha_service = get_dasha_service()

    # Generate dashas
    try:
        dashas = await dasha_service.generate_dashas(birth_data)
        print("Generated Dashas:", dashas)

        # Assertions
        assert dashas is not None, "Dashas should not be None"
        assert isinstance(dashas, dict), "Dashas should be a dictionary"
        assert "mahadashas" in dashas, "Dashas should contain 'mahadashas' key"
        assert isinstance(dashas["mahadashas"], list), "'mahadashas' should be a list"
        assert len(dashas["mahadashas"]) > 0, "'mahadashas' should not be empty"
    except Exception as e:
        pytest.fail(f"Failed to generate dashas: {str(e)}")
