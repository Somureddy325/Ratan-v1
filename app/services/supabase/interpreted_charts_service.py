"""
InterpretedChartsService - Step 2: Service Layer for Interpreted Chart Storage
Handles CRUD operations for interpreted chart data storage and retrieval
"""

from .client import get_pg_client
from .base_service import BaseService
from .db_utils import handle_not_found, row_to_dict
import json
import logging
from typing import Any, Optional, Dict, List
from app.core.errors import NotFoundError, SupabaseError
from datetime import datetime
import uuid

logger = logging.getLogger(__name__)

class InterpretedChartsService(BaseService):
    """Database service for interpreted chart data storage and retrieval."""
    table_name = "interpreted_charts"

    async def store_interpretation(
        self, 
        user_id: str, 
        chart_type: str,
        interpretation_data: dict,
        chart_subtype: str = None,
        summary: str = None,
        confidence_score: float = None,
        token_count: int = None,
        processing_time_ms: int = None,
        llm_model: str = "gpt-4",
        interpreter_version: str = "1.0"
    ) -> dict:
        """
        Store or update interpreted chart data for a user.
        
        Args:
            user_id: User identifier
            chart_type: Type of chart ('natal', 'd9', 'd10', etc.)
            interpretation_data: Full interpretation response (JSONB)
            chart_subtype: Optional subtype (e.g., 'vimshottari' for dashas)
            summary: Brief summary for quick display
            confidence_score: Optional confidence score (0.0-1.0)
            token_count: Token usage for optimization tracking
            processing_time_ms: Processing time in milliseconds
            llm_model: LLM model used for interpretation
            interpreter_version: Version of interpreter used
            
        Returns:
            Stored interpretation record
            
        Raises:
            DatabaseError: If storage fails
        """
        client = await get_pg_client()
        
        try:
            # Convert interpretation_data to JSON string if it's a dict
            if isinstance(interpretation_data, dict):
                interpretation_json = json.dumps(interpretation_data)
            else:
                interpretation_json = interpretation_data
            
            # Use UPSERT (INSERT ... ON CONFLICT ... DO UPDATE)
            query = """
                INSERT INTO interpreted_charts (
                    user_id, chart_type, chart_subtype, interpreter_version,
                    interpretation_data, summary, confidence_score, 
                    token_count, processing_time_ms, llm_model,
                    created_at, updated_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, NOW(), NOW())
                ON CONFLICT (user_id, chart_type, chart_subtype)
                DO UPDATE SET
                    interpretation_data = EXCLUDED.interpretation_data,
                    summary = EXCLUDED.summary,
                    confidence_score = EXCLUDED.confidence_score,
                    token_count = EXCLUDED.token_count,
                    processing_time_ms = EXCLUDED.processing_time_ms,
                    llm_model = EXCLUDED.llm_model,
                    interpreter_version = EXCLUDED.interpreter_version,
                    updated_at = NOW()
                RETURNING *;
            """
            
            row = await client.fetchrow(
                query, 
                user_id, chart_type, chart_subtype, interpreter_version,
                interpretation_json, summary, confidence_score,
                token_count, processing_time_ms, llm_model
            )
            
            if not row:
                raise SupabaseError(f"Failed to store interpretation for user {user_id}, chart {chart_type}")
            
            result = row_to_dict(row)
            
            # Parse interpretation_data back to dict if it's JSON string
            if isinstance(result.get('interpretation_data'), str):
                try:
                    result['interpretation_data'] = json.loads(result['interpretation_data'])
                except Exception:
                    pass
            
            logger.info(f"✅ Stored interpretation: user={user_id}, chart={chart_type}, tokens={token_count}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Failed to store interpretation: {e}")
            raise SupabaseError(f"Failed to store interpretation: {str(e)}")

    async def get_interpretation(
        self, 
        user_id: str, 
        chart_type: str, 
        chart_subtype: str = None
    ) -> Optional[dict]:
        """
        Get interpreted chart data for a user and chart type.
        
        Args:
            user_id: User identifier
            chart_type: Type of chart ('natal', 'd9', 'd10', etc.)
            chart_subtype: Optional subtype filter
            
        Returns:
            Interpretation data dictionary or None if not found
        """
        client = await get_pg_client()
        
        try:
            query = """
                SELECT * FROM interpreted_charts 
                WHERE user_id = $1 AND chart_type = $2 
                AND ($3::text IS NULL OR chart_subtype = $3)
                ORDER BY created_at DESC 
                LIMIT 1;
            """
            
            row = await client.fetchrow(query, user_id, chart_type, chart_subtype)
            
            if not row:
                return None
            
            result = row_to_dict(row)
            
            # Parse interpretation_data if it's JSON string
            if isinstance(result.get('interpretation_data'), str):
                try:
                    result['interpretation_data'] = json.loads(result['interpretation_data'])
                except Exception:
                    pass
            
            logger.info(f"📖 Retrieved interpretation: user={user_id}, chart={chart_type}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Failed to get interpretation: {e}")
            raise SupabaseError(f"Failed to get interpretation: {str(e)}")

    async def get_user_interpretations(
        self, 
        user_id: str, 
        chart_types: List[str] = None
    ) -> Dict[str, dict]:
        """
        Get all interpreted chart data for a user.
        
        Args:
            user_id: User identifier
            chart_types: Optional list of chart types to filter
            
        Returns:
            Dictionary mapping chart_type to interpretation data
        """
        client = await get_pg_client()
        
        try:
            if chart_types:
                query = """
                    SELECT DISTINCT ON (chart_type, chart_subtype) * 
                    FROM interpreted_charts 
                    WHERE user_id = $1 AND chart_type = ANY($2)
                    ORDER BY chart_type, chart_subtype, created_at DESC;
                """
                rows = await client.fetch(query, user_id, chart_types)
            else:
                query = """
                    SELECT DISTINCT ON (chart_type, chart_subtype) * 
                    FROM interpreted_charts 
                    WHERE user_id = $1
                    ORDER BY chart_type, chart_subtype, created_at DESC;
                """
                rows = await client.fetch(query, user_id)
            
            result = {}
            for row in rows:
                row_dict = row_to_dict(row)
                
                # Parse interpretation_data if it's JSON string
                if isinstance(row_dict.get('interpretation_data'), str):
                    try:
                        row_dict['interpretation_data'] = json.loads(row_dict['interpretation_data'])
                    except Exception:
                        pass
                
                # Create composite key for chart type + subtype
                key = row_dict['chart_type']
                if row_dict.get('chart_subtype'):
                    key += f"_{row_dict['chart_subtype']}"
                
                result[key] = row_dict
            
            logger.info(f"📖 Retrieved {len(result)} interpretations for user {user_id}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Failed to get user interpretations: {e}")
            raise SupabaseError(f"Failed to get user interpretations: {str(e)}")

    async def delete_interpretation(
        self, 
        user_id: str, 
        chart_type: str, 
        chart_subtype: str = None
    ) -> bool:
        """
        Delete interpreted chart data for a user and chart type.
        
        Args:
            user_id: User identifier
            chart_type: Type of chart
            chart_subtype: Optional subtype
            
        Returns:
            True if deleted, False if not found
        """
        client = await get_pg_client()
        
        try:
            query = """
                DELETE FROM interpreted_charts 
                WHERE user_id = $1 AND chart_type = $2 
                AND ($3::text IS NULL OR chart_subtype = $3);
            """
            
            result = await client.execute(query, user_id, chart_type, chart_subtype)
            
            # Extract number of deleted rows from result string like "DELETE 1"
            deleted_count = int(result.split()[-1]) if result.split() else 0
            
            if deleted_count > 0:
                logger.info(f"🗑️  Deleted interpretation: user={user_id}, chart={chart_type}")
                return True
            else:
                logger.info(f"⚠️  No interpretation found to delete: user={user_id}, chart={chart_type}")
                return False
            
        except Exception as e:
            logger.error(f"❌ Failed to delete interpretation: {e}")
            raise SupabaseError(f"Failed to delete interpretation: {str(e)}")

    async def get_interpretation_stats(self, user_id: str = None) -> dict:
        """
        Get statistics about interpretations.
        
        Args:
            user_id: Optional user filter
            
        Returns:
            Statistics dictionary
        """
        client = await get_pg_client()
        
        try:
            if user_id:
                query = """
                    SELECT 
                        COUNT(*) as total_interpretations,
                        COUNT(DISTINCT chart_type) as unique_chart_types,
                        AVG(token_count) as avg_token_count,
                        AVG(processing_time_ms) as avg_processing_time_ms,
                        MAX(created_at) as last_interpretation
                    FROM interpreted_charts 
                    WHERE user_id = $1;
                """
                row = await client.fetchrow(query, user_id)
            else:
                query = """
                    SELECT 
                        COUNT(*) as total_interpretations,
                        COUNT(DISTINCT user_id) as unique_users,
                        COUNT(DISTINCT chart_type) as unique_chart_types,
                        AVG(token_count) as avg_token_count,
                        AVG(processing_time_ms) as avg_processing_time_ms,
                        MAX(created_at) as last_interpretation
                    FROM interpreted_charts;
                """
                row = await client.fetchrow(query)
            
            return row_to_dict(row) if row else {}
            
        except Exception as e:
            logger.error(f"❌ Failed to get interpretation stats: {e}")
            raise SupabaseError(f"Failed to get interpretation stats: {str(e)}")

# Create singleton instance
interpreted_charts_service = InterpretedChartsService()
