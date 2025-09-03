import logging
from fastapi import FastAPI
from ..services.supabase.client import get_supabase_client
from ..services.openai.client import get_openai_client
from ..services.astro_engine.client import get_astro_engine_client


logger = logging.getLogger(__name__)


async def startup_event_handler(app: FastAPI) -> None:
    """
    Initialize services on application startup
    """
    try:
        # Initialize Supabase client
        supabase = get_supabase_client()
        app.state.supabase = supabase
        logger.info("Supabase client initialized")
        
        # Initialize OpenAI client
        openai = get_openai_client()
        app.state.openai = openai
        logger.info("OpenAI client initialized")
        
        # Check Astro Engine availability
        astro_engine = get_astro_engine_client()
        is_healthy = await astro_engine.check_health()
        app.state.astro_engine = astro_engine
        
        if is_healthy:
            logger.info("Astro Engine is available")
        else:
            logger.warning("Astro Engine is not available")
        
        logger.info("Application startup complete")
    except Exception as e:
        logger.error(f"Error during startup: {str(e)}")
        raise


async def shutdown_event_handler(app: FastAPI) -> None:
    """
    Clean up resources on application shutdown
    """
    try:
        # Close any open connections or resources
        logger.info("Application shutdown complete")
    except Exception as e:
        logger.error(f"Error during shutdown: {str(e)}")
        raise
