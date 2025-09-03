from .client import get_pg_client
from .base_service import BaseService
from .db_utils import handle_not_found
import json
from typing import Any, Optional
from app.core.errors import NotFoundError

class NatalChartDB(BaseService):
    table_name = "natal_charts"

    async def get_natal_chart(self, user_id: str) -> Optional[Any]:
        client = await get_pg_client()
        record = await self.get_latest_by_user(client, user_id)
        if not record:
            raise NotFoundError(f"Natal chart not found for user {user_id}")
        chart_data = record.get("chart_data")
        if isinstance(chart_data, str):
            try:
                chart_data = json.loads(chart_data)
            except Exception:
                pass
        return chart_data
