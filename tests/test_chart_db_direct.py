import pytest
import asyncio

import os
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import logging
logging.basicConfig(level=logging.INFO)

import asyncio
from app.services.supabase.natal import NatalChartDB
from app.services.supabase.transit import TransitChartDB

async def main():
    user_id = "3468da25-b6c9-402f-869e-4c96b71076cf"

    print("--- NATAL CHART FETCH ---")
    try:
        chart = await NatalChartDB.get_natal_chart(user_id)
        print("NATAL CHART OUTPUT:", chart)
    except Exception as e:
        print("Error fetching natal chart:", e)

    print("\n--- TRANSIT CHART FETCH ---")
    try:
        chart = await TransitChartDB.get_transit_chart(user_id)
        print("TRANSIT CHART OUTPUT:", chart)
    except Exception as e:
        print("Error fetching transit chart:", e)

if __name__ == "__main__":
    asyncio.run(main())
