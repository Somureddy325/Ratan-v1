import logging
import httpx
from typing import Dict, Any, Optional
from app.core.config import settings

from ...core.errors import AstroEngineError


logger = logging.getLogger(__name__)


class AstroEngineClient:
    """
    Client for the Astro Engine API
    """
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(AstroEngineClient, cls).__new__(cls)
            cls._instance.base_url = "https://astro-engine-1052447119554.asia-south1.run.app"
            logger.info(f"[DEBUG] Loaded ASTRO_ENGINE_URL = {cls._instance.base_url}")
            cls._instance.api_key = settings.ASTRO_ENGINE_API_KEY
            cls._instance.headers = {}
            
            if cls._instance.api_key:
                cls._instance.headers["Authorization"] = f"Bearer {cls._instance.api_key}"
            
            logger.info(f"AstroEngine client initialized with URL: {cls._instance.base_url}")
        return cls._instance
    
    async def _make_request(self, method: str, endpoint: str, json_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Make a request to the Astro Engine API
        """
        url = f"{self.base_url}{endpoint}"
        
        try:
            async with httpx.AsyncClient() as client:
                if method.lower() == "get":
                    response = await client.get(url, headers=self.headers, timeout=30)
                elif method.lower() == "post":
                    response = await client.post(url, json=json_data, headers=self.headers, timeout=30)
                else:
                    raise AstroEngineError(f"Unsupported HTTP method: {method}")
                
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as e:
            error_detail = ""
            try:
                error_detail = e.response.json().get("detail", str(e))
            except:
                error_detail = str(e)
            
            logger.error(f"Astro Engine API error: {error_detail}")
            raise AstroEngineError(f"Astro Engine API error: {error_detail}")
        except httpx.RequestError as e:
            logger.error(f"Astro Engine request error: {str(e)}")
            raise AstroEngineError(f"Astro Engine request error: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error with Astro Engine: {str(e)}")
            raise AstroEngineError(f"Unexpected error with Astro Engine: {str(e)}")
    
    async def check_health(self) -> bool:
        """
        Check if the Astro Engine is running
        """
        try:
            response = await self._make_request("get", "/health")
            return response.get("status") == "healthy"
        except Exception as e:
            logger.warning(f"Astro Engine health check failed: {str(e)}")
            return False
    
    async def generate_natal_chart(self, birth_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a natal chart
        """
        try:
            response = await self._make_request("post", "/lahiri/natal", birth_data)
            return response
        except Exception as e:
            logger.error(f"Error generating natal chart: {str(e)}")
            raise
        

    
    async def generate_transit_chart(self, birth_data: Dict[str, Any], transit_date: str) -> Dict[str, Any]:
        """
        Generate a transit chart
        """
        try:
            data = {**birth_data, "transit_date": transit_date}
            response = await self._make_request("post", "/lahiri/transit", data)
            return response
        except Exception as e:
            logger.error(f"Error generating transit chart: {str(e)}")
            raise
    async def generate_moon_chart(self, birth_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a Moon chart
        """
        try:
            response = await self._make_request("post", "/lahiri/calculate_moon_chart", birth_data)
            return response
        except Exception as e:
            logger.error(f"Error generating moon chart: {str(e)}")
            raise

    async def generate_bhava_chart(self, birth_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a Bhava chart
        """
        try:
            response = await self._make_request("post", "/lahiri/calculate_sripathi_bhava", birth_data)
            return response
        except Exception as e:
            logger.error(f"Error generating bhava chart: {str(e)}")
            raise

    async def generate_navamsa_chart(self, birth_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a D-9 (Navamsa) chart
        """
        try:
            response = await self._make_request("post", "/lahiri/navamsa", birth_data)
            return response
        except Exception as e:
            logger.error(f"Error generating navamsa chart: {str(e)}")
            raise

    async def generate_d10_chart(self, birth_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a D-10 chart
        """
        try:
            response = await self._make_request("post", "/lahiri/calculate_d10", birth_data)
            return response
        except Exception as e:
            logger.error(f"Error generating d10 chart: {str(e)}")
            raise


    async def generate_synastry_chart(self, person1_data: Dict[str, Any], person2_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a synastry chart
        """
        try:
            data = {
                "person1": person1_data,
                "person2": person2_data
            }
            response = await self._make_request("post", "/charts/synastry", data)
            return response
        except Exception as e:
            logger.error(f"Error generating synastry chart: {str(e)}")
            raise

    async def generate_dashas(self, birth_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate dashas for a user.
        """
        try:
            response = await self._make_request("post", "/lahiri/calculate_sookshma_prana_dashas", birth_data)
            return response
        except Exception as e:
            logger.error(f"Error generating dashas: {str(e)}")
            raise
    async def generate_d2_chart(self, birth_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a D-2 chart
        """
        try:
            response = await self._make_request("post", "/lahiri/calculate_d2_hora", birth_data)
            return response
        except Exception as e:
            logger.error(f"Error generating d2 chart: {str(e)}")
            raise
    async def generate_d3_chart(self, birth_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a D-3 chart
        """
        try:
            response = await self._make_request("post", "/lahiri/calculate_d3", birth_data)
            return response
        except Exception as e:
            logger.error(f"Error generating d3 chart: {str(e)}")
            raise
    async def generate_d4_chart(self, birth_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a D-4 chart
        """
        try:
            response = await self._make_request("post", "/lahiri/calculate_d4", birth_data)
            return response
        except Exception as e:
            logger.error(f"Error generating d4 chart: {str(e)}")
            raise
    async def generate_d7_chart(self, birth_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a D-7 chart
        """
        try:
            response = await self._make_request("post", "/lahiri/calculate_d7_chart", birth_data)
            return response
        except Exception as e:
            logger.error(f"Error generating d7 chart: {str(e)}")
            raise
    async def generate_d9_chart(self, birth_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a D-9 chart
        """
        try:
            response = await self._make_request("post", "/lahiri/calculate_d9", birth_data)
            return response
        except Exception as e:
            logger.error(f"Error generating d9 chart: {str(e)}")
            raise
    async def generate_d10_chart(self, birth_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a D-10 chart
        """
        try:
            response = await self._make_request("post", "/lahiri/calculate_d10", birth_data)
            return response
        except Exception as e:
            logger.error(f"Error generating d10 chart: {str(e)}")
            raise
    async def generate_d12_chart(self,birth_data:Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a D-12 chart
        """
        try:
            response = await self._make_request("post", "/lahiri/calculate_d12", birth_data)
            return response
        except Exception as e:
            logger.error(f"Error generating d12 chart: {str(e)}")
            raise
    async def generate_d27_chart(self, birth_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a D-27 chart
        """
        try:
            response = await self._make_request("post", "/lahiri/calculate_d27", birth_data)
            return response
        except Exception as e:
            logger.error(f"Error generating d27 chart: {str(e)}")
            raise
    async def generate_d30_chart(self, birth_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a D-30 chart
        """
        try:
            response = await self._make_request("post", "/lahiri/calculate_d30", birth_data)
            return response
        except Exception as e:
            logger.error(f"Error generating d30 chart: {str(e)}")
            raise
    async def generate_astakavarga(self, birth_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a Astakavarga chart
        """
        try:
            response = await self._make_request("post", "/lahiri/calculate_sarvashtakavarga", birth_data)
            return response
        except Exception as e:
            logger.error(f"Error generating Astakavarga chart: {str(e)}")
            raise
    


def get_astro_engine_client() -> AstroEngineClient:
    """
    Get the Astro Engine client instance
    """
    return AstroEngineClient()
