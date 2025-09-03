from .client import get_pg_client
from .base_service import BaseService
from .db_utils import row_to_dict, handle_not_found
from app.core.errors import NotFoundError
from typing import Any, Optional
import json

class DerivedChartDB(BaseService):
    table_name = "derived_charts"
    FIXED_CHART_CODES = ["MOON", "BHAVA", "D-10", "D-9","D-2", "D-4", "D-3", "D-12", "D-27", "D-30"]

    """async def get_derived_chart(self, user_id: str, chart_code: str) -> Optional[Any]:
        client = await get_pg_client()
        record = await self.get_latest_by_fields(client, "user_id", user_id, "chart_code", chart_code)
        handle_not_found(record, f"Derived chart for user {user_id} and chart_code {chart_code} not found")
        chart_data = record.get("chart_data") if record else None
        if isinstance(chart_data, str):
            try:
                chart_data = json.loads(chart_data)
            except Exception:
                pass
        return chart_data"""

    async def get_all_fixed_derived_charts(self, user_id: str) -> dict:
        client = await get_pg_client()
        records = await self.get_latest_by_field_values(
            client, "user_id", user_id, "chart_code", self.FIXED_CHART_CODES
        )

        # Initialize all fixed chart codes to None
        result = {code: None for code in self.FIXED_CHART_CODES}

        # Populate only the ones returned from DB
        for code, record in records.items():
            if record:
                data = record.get("chart_data")
                if isinstance(data, str):
                    try:
                        data = json.loads(data)
                    except Exception:
                        pass
                result[code] = data

        # Raise error only if all are None
        if all(v is None for v in result.values()):
            raise NotFoundError(f"No valid derived charts found for user {user_id}")

        return result