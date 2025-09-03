import pytest
from app.services.session.bootstrap import initialize_session

@pytest.mark.asyncio
async def test_initialize_session_user_data_only():
    user_id = "9e1def97-d14a-4cc0-9f3d-61aa2492bbe9"
    
    result = await initialize_session(user_id)

    # Key presence
    assert "user" in result
    assert "natal_interpreted" in result
    assert "transit_interpreted" in result
    assert "dashas" in result
    assert "derived_interpreted" in result

    # Type checks
    assert isinstance(result["user"], dict)
    assert isinstance(result["natal_interpreted"], dict)
    assert isinstance(result["transit_interpreted"], dict)
    assert isinstance(result["dashas"], list)
    assert isinstance(result["derived_interpreted"], dict)

    # Content checks
    assert result["natal_interpreted"], "Expected natal_interpreted to be non-empty"
    assert result["transit_interpreted"], "Expected transit_interpreted to be non-empty"
    assert result["derived_interpreted"], "Expected derived_interpreted to be non-empty"
    assert len(result["dashas"]) > 0, "Dashas should contain at least one entry"

    # Debug output
    print("User Data:", result["user"])
    print("Natal Interpreted:", result["natal_interpreted"])
    print("Transit Interpreted:", result["transit_interpreted"])
    print("Derived Interpreted:", result["derived_interpreted"])
    print("Dashas:", result["dashas"])
