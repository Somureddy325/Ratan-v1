# app/services/main_astro_server/client.py
import logging
from typing import Dict, Any, Optional

# Import existing Supabase services to use as temporary backends for the stub
from app.services.supabase.users import UserService
from app.services.supabase.natal import NatalChartDB
from app.services.supabase.derived_charts import D9Db, D2Db, D3Db, D4Db, D7Db, D12Db, D27Db, D30Db
from app.services.supabase.transit import TransitChartDB

logger = logging.getLogger(__name__)

class MainAstroServerClient:
    _instance = None  # Singleton pattern

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(MainAstroServerClient, cls).__new__(cls)
            # Initialize existing Supabase service instances for prototype fallback
            cls._instance._user_service = UserService()
            cls._instance._natal_db = NatalChartDB()
            # Initialize other specific DB services used by MiniInterpreters' _get_X_chart_data
            cls._instance._derived_dbs = {
                "d9": D9Db(), "d2": D2Db(), "d3": D3Db(), "d4": D4Db(),
                "d7": D7Db(), "d12": D12Db(), "d27": D27Db(), "d30": D30Db(),
            }
            cls._instance._transit_db = TransitChartDB()
            logger.info("MainAstroServerClient (prototype stub) initialized.")
        return cls._instance

    async def get_user_profile(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Prototype stub: Gets user profile by calling the existing UserService.
        In production, this would call the actual external Main Astro Server API.
        """
        logger.info(f"MainAstroServerClient (stub): Fetching user profile for {user_id}")
        try:
            user_data = await self._user_service.get_user_by_id(user_id)
            return user_data
        except Exception as e:
            logger.error(f"MainAstroServerClient (stub) error fetching user profile: {e}")
            raise

    async def get_chart_data(self, user_id: str, chart_type: str) -> Optional[Dict[str, Any]]:
        """
        Prototype stub: Gets raw chart data by calling relevant existing Supabase DB services.
        In production, this would call the actual external Main Astro Server API.
        """
        logger.info(f"MainAstroServerClient (stub): Fetching chart data for {chart_type}, user {user_id}")
        try:
            chart_type_lower = chart_type.lower()
            if chart_type_lower == "natal":
                return await self._natal_db.get_natal_chart(user_id)
            elif chart_type_lower == "transit":
                return await self._transit_db.get_transit_chart(user_id)
            elif chart_type_lower in self._derived_dbs:
                # D9Db, D2Db etc. have get_d9_chart, get_d2_chart. They are not generic get_chart.
                # We need to call the specific method.
                if chart_type_lower == "d9":
                    return await self._derived_dbs["d9"].get_d9_chart(user_id)
                elif chart_type_lower == "d2":
                    return await self._derived_dbs["d2"].get_d2_chart(user_id)
                elif chart_type_lower == "d3":
                    return await self._derived_dbs["d3"].get_d3_chart(user_id)
                elif chart_type_lower == "d4":
                    return await self._derived_dbs["d4"].get_d4_chart(user_id)
                elif chart_type_lower == "d7":
                    return await self._derived_dbs["d7"].get_d7_chart(user_id)
                elif chart_type_lower == "d12":
                    return await self._derived_dbs["d12"].get_d12_chart(user_id)
                elif chart_type_lower == "d27":
                    return await self._derived_dbs["d27"].get_d27_chart(user_id)
                elif chart_type_lower == "d30":
                    return await self._derived_dbs["d30"].get_d30_chart(user_id)
            # For charts like Bhava, Moon, Astakavarga, Dashas, which might not have direct DB storage,
            # this stub method should return None, allowing fall back to AstroEngine as already implemented.
            elif chart_type_lower == "bhava":
                # For prototype, assume no DB storage for Bhava, go to AstroEngine
                return None
            elif chart_type_lower == "moon":
                # For prototype, assume no DB storage for Moon, go to AstroEngine
                return None
            elif chart_type_lower == "astakavarga" or chart_type_lower == "dashas":
                return None  # Explicitly no DB lookup as per previous clarifications
            else:
                logger.warning(f"MainAstroServerClient (stub): Chart type {chart_type} not handled or no DB stub defined.")
                return None
        except Exception as e:
            logger.error(f"MainAstroServerClient (stub) error fetching chart data for {chart_type}: {e}")
            raise

def get_main_astro_server_client() -> MainAstroServerClient:
    return MainAstroServerClient()
