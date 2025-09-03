from .client import get_pg_client
from .base_service import BaseService
from .db_utils import handle_not_found
from app.core.errors import NotFoundError
import json
from typing import Any, Optional

class TransitChartDB(BaseService):
    table_name = "transit_charts"

    async def get_transit_chart(self, user_id: str) -> Optional[Any]:
        client = await get_pg_client()
        record = await self.get_latest_by_user(client, user_id)
        if not record:
            raise NotFoundError(f"Transit chart not found for user {user_id}")
        chart_data = record.get("chart_data")
        if isinstance(chart_data, str):
            try:
                chart_data = json.loads(chart_data)
            except Exception:
                pass
        return chart_data
