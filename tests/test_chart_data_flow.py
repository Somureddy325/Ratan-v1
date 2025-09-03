import asyncio
import pytest

from app.services.supabase.natal import NatalChartDB
from app.services.supabase.transit import TransitChartDB
from app.services.astro_engine.natal_chart import get_natal_chart_service
from app.services.chart_interpreter.interpreter import get_chart_interpreter_service
from app.services.chart_orchestrator import get_or_generate_natal_chart, get_or_generate_transit_chart

USER_ID = "4bb66ab8-a7c2-4859-b4b2-ce088fe54105"  # Replace with a test user ID present in your DB

from app.services.chart_utils import normalize_chart_data

@pytest.mark.asyncio
async def test_chart_data_db_and_interpreter_consistency():
    nat_service = get_natal_chart_service()
    interpreter = get_chart_interpreter_service()

    # --- NATAL CHART TESTS ---
    print("\n===== NATAL CHART TEST =====")
    natal_chart = await get_or_generate_natal_chart(USER_ID)
    assert natal_chart is not None, "No natal chart found/generated for user"
    print("Natal chart (raw):", natal_chart)
    natal_chart_normalized = normalize_chart_data(natal_chart)
    
    natal_context = await interpreter.create_chart_context(natal_chart_normalized, query_type="general", token_limit=100)
    print("Interpreter context from natal chart:", natal_context)

    def check_chart_structure(chart):
        print("planets:", chart.get("planets"))
        print("houses:", chart.get("houses"))
        print("ascendant:", chart.get("ascendant"))

    print("--- Natal Chart Structure ---")
    check_chart_structure(natal_chart_normalized)

    # --- TRANSIT CHART TESTS ---
    print("\n===== TRANSIT CHART TEST =====")
    transit_chart = await get_or_generate_transit_chart(USER_ID)
    assert transit_chart is not None, "No transit chart found/generated for user"
    print("Transit chart (raw):", transit_chart)
    transit_chart_normalized = normalize_chart_data(transit_chart)
    
    transit_context = await interpreter.create_chart_context(transit_chart_normalized, query_type="general", token_limit=100)
    print("Interpreter context from transit chart:", transit_context)

    print("--- Transit Chart Structure ---")
    check_chart_structure(transit_chart_normalized)

    # Assert structure is compatible with interpreter expectations
    for chart in [natal_chart_normalized, transit_chart_normalized]:
        assert isinstance(chart.get("planets"), list), "planets should be a list"
        assert isinstance(chart.get("houses"), list), "houses should be a list"
        assert isinstance(chart.get("ascendant"), dict) or chart.get("ascendant") is None, "ascendant should be a dict or None"

    # Assert interpreter context is not just unknowns
    assert "Unknown" not in natal_context or "Unknown" not in transit_context, "Interpreter context is not extracting info properly"

import sys
import importlib


if __name__ == "__main__":
    asyncio.run(test_chart_data_db_and_interpreter_consistency())
