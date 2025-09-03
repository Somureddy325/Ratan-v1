from .client import get_pg_client
from .base_service import BaseService
from .db_utils import handle_not_found
import json
import logging
from typing import Any, Optional
from app.core.errors import NotFoundError

logger = logging.getLogger(__name__)

class D9Db(BaseService):
    """Database service for D9 (Navamsa) charts."""
    table_name = "derived_charts"
    chart_code = "D-9"

    async def get_d9_chart(self, user_id: str) -> Optional[Any]:
        """
        Get D9 chart data from database.
        
        Args:
            user_id: User identifier
            
        Returns:
            Chart data dictionary or None if not found
            
        Raises:
            NotFoundError: If chart not found in database
        """
        client = await get_pg_client()
        record = await self.get_latest_by_field_value(
            client, "user_id", user_id, "chart_code", self.chart_code
        )
        if not record:
            raise NotFoundError(f"D9 chart not found for user {user_id}")
        
        chart_data = record.get("chart_data")
        if isinstance(chart_data, str):
            try:
                chart_data = json.loads(chart_data)
            except Exception:
                pass
        return chart_data

class D2Db(BaseService):
    """Database service for D2 (Hora) charts."""
    table_name = "derived_charts"
    chart_code = "D-2"

    async def get_d2_chart(self, user_id: str) -> Optional[Any]:
        """
        Get D2 chart data from database.
        
        Args:
            user_id: User identifier
            
        Returns:
            Chart data dictionary or None if not found
            
        Raises:
            NotFoundError: If chart not found in database
        """
        client = await get_pg_client()
        record = await self.get_latest_by_field_value(
            client, "user_id", user_id, "chart_code", self.chart_code
        )
        if not record:
            raise NotFoundError(f"D2 chart not found for user {user_id}")
        
        chart_data = record.get("chart_data")
        if isinstance(chart_data, str):
            try:
                chart_data = json.loads(chart_data)
            except Exception:
                pass
        return chart_data

class BhavaDb(BaseService):
    """Database service for Bhava charts."""
    table_name = "derived_charts"
    chart_code = "BHAVA"

    async def get_bhava_chart(self, user_id: str) -> Optional[Any]:
        """
        Get Bhava chart data from database.
        
        Args:
            user_id: User identifier
            
        Returns:
            Chart data dictionary or None if not found
            
        Raises:
            NotFoundError: If chart not found in database
        """
        client = await get_pg_client()
        record = await self.get_latest_by_field_value(
            client, "user_id", user_id, "chart_code", self.chart_code
        )
        if not record:
            raise NotFoundError(f"Bhava chart not found for user {user_id}")
        
        chart_data = record.get("chart_data")
        if isinstance(chart_data, str):
            try:
                chart_data = json.loads(chart_data)
            except Exception:
                pass
        return chart_data

class MoonDb(BaseService):
    """Database service for Moon charts."""
    table_name = "derived_charts"
    chart_code = "MOON"

    async def get_moon_chart(self, user_id: str) -> Optional[Any]:
        """
        Get Moon chart data from database.
        
        Args:
            user_id: User identifier
            
        Returns:
            Chart data dictionary or None if not found
            
        Raises:
            NotFoundError: If chart not found in database
        """
        client = await get_pg_client()
        record = await self.get_latest_by_field_value(
            client, "user_id", user_id, "chart_code", self.chart_code
        )
        if not record:
            raise NotFoundError(f"Moon chart not found for user {user_id}")
        
        chart_data = record.get("chart_data")
        if isinstance(chart_data, str):
            try:
                chart_data = json.loads(chart_data)
            except Exception:
                pass
        return chart_data
    
class D3Db(BaseService):
    """Database service for D3 (Drekkana) charts."""
    table_name = "derived_charts"
    chart_code = "D-3"

    async def get_d3_chart(self, user_id: str) -> Optional[Any]:
        """
        Get D3 chart data from database.
        
        Args:
            user_id: User identifier
            
        Returns:
            Chart data dictionary or None if not found
            
        Raises:
            NotFoundError: If chart not found in database
        """
        client = await get_pg_client()
        record = await self.get_latest_by_field_value(
            client, "user_id", user_id, "chart_code", self.chart_code
        )
        if not record:
            raise NotFoundError(f"D3 chart not found for user {user_id}")
        
        chart_data = record.get("chart_data")
        if isinstance(chart_data, str):
            try:
                chart_data = json.loads(chart_data)
            except Exception:
                pass
        return chart_data
    
class D4Db(BaseService):
    """Database service for D4 (Chaturthamsha) charts."""
    table_name = "derived_charts"
    chart_code = "D-4"

    async def get_d4_chart(self, user_id: str) -> Optional[Any]:
        """
        Get D4 chart data from database.
        
        Args:
            user_id: User identifier
            
        Returns:
            Chart data dictionary or None if not found
            
        Raises:
            NotFoundError: If chart not found in database
        """
        client = await get_pg_client()
        record = await self.get_latest_by_field_value(
            client, "user_id", user_id, "chart_code", self.chart_code
        )
        if not record:
            raise NotFoundError(f"D4 chart not found for user {user_id}")
        
        chart_data = record.get("chart_data")
        if isinstance(chart_data, str):
            try:
                chart_data = json.loads(chart_data)
            except Exception:
                pass
        return chart_data
    
class D7Db(BaseService):
    """Database service for D7 (Saptamsa) charts."""
    table_name = "derived_charts"
    chart_code = "D-7"

    async def get_d7_chart(self, user_id: str) -> Optional[Any]:
        """
        Get D7 chart data from database.
        
        Args:
            user_id: User identifier
            
        Returns:
            Chart data dictionary or None if not found
            
        Raises:
            NotFoundError: If chart not found in database
        """
        client = await get_pg_client()
        record = await self.get_latest_by_field_value(
            client, "user_id", user_id, "chart_code", self.chart_code
        )
        if not record:
            raise NotFoundError(f"D7 chart not found for user {user_id}")
        
        chart_data = record.get("chart_data")
        if isinstance(chart_data, str):
            try:
                chart_data = json.loads(chart_data)
            except Exception:
                pass
        return chart_data
    
class D10Db(BaseService):
    """Database service for D10 (Dasamsa) charts."""
    table_name = "derived_charts"
    chart_code = "D-10"

    async def get_d10_chart(self, user_id: str) -> Optional[Any]:
        """
        Get D10 chart data from database.
        
        Args:
            user_id: User identifier
            
        Returns:
            Chart data dictionary or None if not found
            
        Raises:
            NotFoundError: If chart not found in database
        """
        client = await get_pg_client()
        record = await self.get_latest_by_field_value(
            client, "user_id", user_id, "chart_code", self.chart_code
        )
        if not record:
            raise NotFoundError(f"D10 chart not found for user {user_id}")
        
        chart_data = record.get("chart_data")
        if isinstance(chart_data, str):
            try:
                chart_data = json.loads(chart_data)
            except Exception:
                pass
        return chart_data
    
class D12Db(BaseService):
    """Database service for D12 (Dwadashamsa) charts."""
    table_name = "derived_charts"
    chart_code = "D-12"

    async def get_d12_chart(self, user_id: str) -> Optional[Any]:
        """
        Get D12 chart data from database.
        
        Args:
            user_id: User identifier
            
        Returns:
            Chart data dictionary or None if not found
            
        Raises:
            NotFoundError: If chart not found in database
        """
        client = await get_pg_client()
        record = await self.get_latest_by_field_value(
            client, "user_id", user_id, "chart_code", self.chart_code
        )
        if not record:
            raise NotFoundError(f"D12 chart not found for user {user_id}")
        
        chart_data = record.get("chart_data")
        if isinstance(chart_data, str):
            try:
                chart_data = json.loads(chart_data)
            except Exception:
                pass
        return chart_data
    
class D27Db(BaseService):
    """Database service for D27 (Dvimshamsa) charts."""
    table_name = "derived_charts"
    chart_code = "D-27"

    async def get_d27_chart(self, user_id: str) -> Optional[Any]:
        """
        Get D27 chart data from database.
        
        Args:
            user_id: User identifier
            
        Returns:
            Chart data dictionary or None if not found
            
        Raises:
            NotFoundError: If chart not found in database
        """
        client = await get_pg_client()
        record = await self.get_latest_by_field_value(
            client, "user_id", user_id, "chart_code", self.chart_code
        )
        if not record:
            raise NotFoundError(f"D27 chart not found for user {user_id}")
        
        chart_data = record.get("chart_data")
        if isinstance(chart_data, str):
            try:
                chart_data = json.loads(chart_data)
            except Exception:
                pass
        return chart_data
    
class D30Db(BaseService):
    """Database service for D30 (Trimsamsa) charts."""
    table_name = "derived_charts"
    chart_code = "D-30"

    async def get_d30_chart(self, user_id: str) -> Optional[Any]:
        """
        Get D30 chart data from database.
        
        Args:
            user_id: User identifier
            
        Returns:
            Chart data dictionary or None if not found
            
        Raises:
            NotFoundError: If chart not found in database
        """
        client = await get_pg_client()
        record = await self.get_latest_by_field_value(
            client, "user_id", user_id, "chart_code", self.chart_code
        )
        if not record:
            raise NotFoundError(f"D30 chart not found for user {user_id}")
        
        chart_data = record.get("chart_data")
        if isinstance(chart_data, str):
            try:
                chart_data = json.loads(chart_data)
            except Exception:
                pass
        return chart_data


