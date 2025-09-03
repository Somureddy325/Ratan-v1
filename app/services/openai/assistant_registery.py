import logging
from typing import Dict, List, Optional, Tuple
from collections import defaultdict

from app.core.config import settings

logger = logging.getLogger(__name__)

class AssistantMetadata:
    def __init__(self, assistant_id: str, api_key: str):
        self.assistant_id = assistant_id
        self.api_key = api_key
        self.load = 0  # Number of assigned users/threads
        self.healthy = True

class AssistantRegistry:
    def __init__(self):
        self._assistants: Dict[str, AssistantMetadata] = {}

    def register_assistants(self, assistant_configs: List[Dict[str, str]]):
        """
        Each config: { 'assistant_id': 'asst_abc123', 'api_key': 'sk-xxxx' }
        """
        for config in assistant_configs:
            aid = config['assistant_id']
            self._assistants[aid] = AssistantMetadata(
                assistant_id=aid,
                api_key=config['api_key']
            )
        logger.info(f"[Registry] Registered assistants: {list(self._assistants.keys())}")

    def get_available_assistant(self, max_load: int = 100) -> Optional[Tuple[str, str]]:
        """Returns (assistant_id, api_key) of the least loaded healthy assistant."""
        healthy = [a for a in self._assistants.values() if a.healthy and a.load < max_load]
        if not healthy:
            logger.warning("[Registry] No healthy assistant available")
            return None
        selected = sorted(healthy, key=lambda a: a.load)[0]
        logger.debug(f"[Registry] Selected assistant {selected.assistant_id} (load={selected.load})")
        return selected.assistant_id, selected.api_key

    def increment_load(self, assistant_id: str):
        if assistant_id in self._assistants:
            self._assistants[assistant_id].load += 1
            logger.debug(f"[Registry] Assistant {assistant_id} load incremented to {self._assistants[assistant_id].load}")

    def decrement_load(self, assistant_id: str):
        if assistant_id in self._assistants:
            self._assistants[assistant_id].load = max(0, self._assistants[assistant_id].load - 1)
            logger.debug(f"[Registry] Assistant {assistant_id} load decremented to {self._assistants[assistant_id].load}")

    def mark_unhealthy(self, assistant_id: str):
        if assistant_id in self._assistants:
            self._assistants[assistant_id].healthy = False
            logger.warning(f"[Registry] Marked assistant {assistant_id} as unhealthy")

    def mark_healthy(self, assistant_id: str):
        if assistant_id in self._assistants:
            self._assistants[assistant_id].healthy = True
            logger.info(f"[Registry] Marked assistant {assistant_id} as healthy")

    def get_assistant_metadata(self, assistant_id: str) -> Optional[AssistantMetadata]:
        return self._assistants.get(assistant_id)

# Singleton instance
_registry_instance: Optional[AssistantRegistry] = None

def get_assistant_registry() -> AssistantRegistry:
    global _registry_instance
    if _registry_instance is None:
        _registry_instance = AssistantRegistry()
        
        # Check if assistant pool is configured in settings
        try:
            pool_ids = settings.ASSISTANT_POOL_IDS
            pool_keys = settings.ASSISTANT_POOL_KEYS
            
            # Filter out empty strings and validate pairing
            valid_pool_ids = [aid for aid in pool_ids if aid.strip()]
            valid_pool_keys = [key for key in pool_keys if key.strip()]
            
            if valid_pool_ids and valid_pool_keys and len(valid_pool_ids) == len(valid_pool_keys):
                pool = []
                for aid, key in zip(valid_pool_ids, valid_pool_keys):
                    pool.append({"assistant_id": aid.strip(), "api_key": key.strip()})
                _registry_instance.register_assistants(pool)
                logger.info(f"[Registry] Configured with {len(pool)} assistants from settings")
            else:
                # Fallback: Use default assistant for prototype
                default_assistant_id = "asst_TX9m2nAuLnMsoBMHfRAKPpsF"
                default_api_key = settings.OPENAI_API_KEY
                
                if default_api_key:
                    fallback_pool = [{"assistant_id": default_assistant_id, "api_key": default_api_key}]
                    _registry_instance.register_assistants(fallback_pool)
                    logger.info(f"[Registry] Using fallback assistant pool with default assistant")
                else:
                    logger.warning("[Registry] No valid assistant pool configuration found and no API key available")
                    
        except AttributeError as e:
            logger.error(f"[Registry] Settings configuration error: {e}")
            # Still try to create a minimal fallback
            if hasattr(settings, 'OPENAI_API_KEY') and settings.OPENAI_API_KEY:
                fallback_pool = [{"assistant_id": "asst_TX9m2nAuLnMsoBMHfRAKPpsF", "api_key": settings.OPENAI_API_KEY}]
                _registry_instance.register_assistants(fallback_pool)
                logger.info("[Registry] Created fallback assistant pool due to settings error")
    
    return _registry_instance
