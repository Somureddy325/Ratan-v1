# tests/test_db_layer.py

import pytest
import asyncio
import sys; print("PYTHONPATH:", sys.path)
from app.services.supabase.users import UserService
from app.services.supabase.natal import NatalChartDB
from app.services.supabase.transit import TransitChartDB
from app.services.supabase.client import get_pg_client
from app.services.session.bootstrap import initialize_session

# @pytest.mark.asyncio
# @pytest.mark.parametrize("user_id", [
#     "4bb66ab8-a7c2-4859-b4b2-ce088fe54105",
#     # Add more IDs as needed
# ])
# async def test_db_access(user_id):
#     client = await get_pg_client()
#     user_service = UserService()
#     natal_service = NatalChartDB()
#     transit_service = TransitChartDB()

#     user = await user_service.get_user_by_id(user_id)
#     assert user is not None

#     natal_chart = await natal_service.get_natal_chart(user_id)
#     assert natal_chart is not None

#     transit_chart = await transit_service.get_transit_chart(user_id)
#     assert transit_chart is not None

@pytest.mark.asyncio
@pytest.mark.parametrize("user_id", [
    "4bb66ab8-a7c2-4859-b4b2-ce088fe54105"  # Replace with a real user_id that has no charts in DB
])
async def test_bootstrap_fetches_from_astro_engine_if_db_missing(user_id):
    try:
        result = await initialize_session(user_id)
        assert result["user"] is not None
        assert result["natal_chart"] is not None
        assert result["transit_chart"] is not None
        # Check interpreted outputs
        assert "natal_interpreted" in result
        assert "transit_interpreted" in result
        # Check minimal structure for transit_interpreted
        # Print interpreted contexts for developer inspection
        import pprint
        print("\nNATAL INTERPRETED CONTEXT:")
        pprint.pprint(result["natal_interpreted"])
        print("\nTRANSIT INTERPRETED CONTEXT:")
        pprint.pprint(result["transit_interpreted"])
        ti = result["transit_interpreted"]
        if ti is not None:
            assert set(ti.keys()) == {"metadata", "planetary_positions", "cross_match", "houses", "nakshatras", "critical_transits"}
    except ValueError as e:
        # If required fields are missing, ensure error message lists missing fields
        assert "Missing required fields" in str(e)