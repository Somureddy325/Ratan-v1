import logging
import time
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class TokenUsageMonitor:
    """
    Monitors and tracks token usage for OpenAI API calls
    """
    
    def __init__(self):
        """Initialize the token usage monitor"""
        self.usage_records = {}  # user_id -> list of usage records
        self.optimization_thresholds = {
            "general": 1000,
            "chart_reading": 2000,
            "transit": 1500,
            "synastry": 2500
        }
        self.thread_reset_threshold = 4000  # Total tokens before suggesting a new thread
        
        # OpenAI GPT-4o mini pricing (as of 2024/2025)
        # Prices are per 1,000 tokens
        self.pricing = {
            "gpt-4o-mini": {
                "prompt_tokens": 0.00015,  # $0.15 per 1,000 prompt tokens
                "completion_tokens": 0.0006  # $0.60 per 1,000 completion tokens
            }
        }
    
    def calculate_cost(self, prompt_tokens: int, completion_tokens: int, model: str = "gpt-4o-mini") -> float:
        """
        Calculate the cost for token usage based on OpenAI pricing.
        
        Args:
            prompt_tokens: Number of prompt tokens
            completion_tokens: Number of completion tokens
            model: Model name (default: gpt-4o-mini)
            
        Returns:
            Cost in USD
        """
        if model not in self.pricing:
            logger.warning(f"Unknown model {model}, using gpt-4o-mini pricing")
            model = "gpt-4o-mini"
        
        pricing = self.pricing[model]
        
        # Calculate cost: (tokens / 1000) * price_per_1000_tokens
        prompt_cost = (prompt_tokens / 1000.0) * pricing["prompt_tokens"]
        completion_cost = (completion_tokens / 1000.0) * pricing["completion_tokens"]
        
        total_cost = prompt_cost + completion_cost
        return round(total_cost, 6)  # Round to 6 decimal places for precision
    
    def log_usage(self, user_id: str, query_type: str, prompt_tokens: int, 
                 completion_tokens: int, total_tokens: int, was_cached: bool = False,
                 query: Optional[str] = None, model: str = "gpt-4o-mini") -> None:
        """
        Log token usage for a request
        
        Args:
            user_id: User ID
            query_type: Type of query (general, chart_reading, transit, synastry)
            prompt_tokens: Number of tokens in the prompt
            completion_tokens: Number of tokens in the completion
            total_tokens: Total tokens used
            was_cached: Whether the response was cached
            query: The user's query (truncated)
            model: Model name for cost calculation
        """
        # Calculate cost for this request
        cost = self.calculate_cost(prompt_tokens, completion_tokens, model)
        
        # Create a new record
        record = {
            "timestamp": datetime.now(),
            "query_type": query_type,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "cost_usd": cost,
            "model": model,
            "was_cached": was_cached,
            "query": query
        }
        
        # Add to user's records
        if user_id not in self.usage_records:
            self.usage_records[user_id] = []
        
        self.usage_records[user_id].append(record)
        
        # Keep only the last 20 records per user to avoid memory issues
        if len(self.usage_records[user_id]) > 20:
            self.usage_records[user_id] = self.usage_records[user_id][-20:]
        
        # Log the usage
        logger.info(f"Token usage for user {user_id}: {prompt_tokens} prompt, {completion_tokens} completion, {total_tokens} total (${cost:.6f}) ({query_type})")
    
    def get_optimization_suggestion(self, user_id: str) -> Optional[str]:
        """
        Get a suggestion for optimizing token usage based on recent usage patterns
        
        Args:
            user_id: User ID
            
        Returns:
            A suggestion message or None if no optimization is needed
        """
        if user_id not in self.usage_records or len(self.usage_records[user_id]) < 3:
            return None
        
        # Get the last 3 records
        recent_records = self.usage_records[user_id][-3:]
        
        # Calculate average token usage
        avg_total_tokens = sum(r["total_tokens"] for r in recent_records) / len(recent_records)
        
        # Check if we're consistently over the threshold for the query type
        query_types = [r["query_type"] for r in recent_records]
        most_common_type = max(set(query_types), key=query_types.count)
        
        threshold = self.optimization_thresholds.get(most_common_type, 1000)
        
        if avg_total_tokens > threshold * 1.5:
            return "To optimize your experience, try asking more focused questions about specific aspects of your chart."
        elif avg_total_tokens > threshold * 1.2:
            return "For more detailed insights, consider breaking your questions into separate focused inquiries."
        
        return None
    
    def should_reset_thread(self, user_id: str) -> bool:
        """
        Check if we should reset the thread for a user based on token usage
        
        Args:
            user_id: User ID
            
        Returns:
            True if the thread should be reset, False otherwise
        """
        if user_id not in self.usage_records or len(self.usage_records[user_id]) < 2:
            return False
        
        # Get all records from the last hour
        recent_time = datetime.now() - timedelta(hours=1)
        recent_records = [r for r in self.usage_records[user_id] 
                         if r["timestamp"] > recent_time]
        
        if not recent_records:
            return False
        
        # Calculate total tokens used in the last hour
        total_tokens = sum(r["total_tokens"] for r in recent_records)
        
        # If we've used more than the threshold, suggest resetting
        return total_tokens > self.thread_reset_threshold
    
    def get_user_usage_summary(self, user_id: str) -> Dict[str, Any]:
        """
        Get a summary of token usage for a user
        
        Args:
            user_id: User ID
            
        Returns:
            A dictionary with usage statistics
        """
        if user_id not in self.usage_records:
            return {
                "total_requests": 0,
                "total_tokens": 0,
                "total_cost_usd": 0.0,
                "avg_tokens_per_request": 0,
                "avg_cost_per_request": 0.0,
                "query_type_breakdown": {}
            }
        
        records = self.usage_records[user_id]
        
        # Calculate statistics
        total_requests = len(records)
        total_tokens = sum(r["total_tokens"] for r in records)
        total_cost = sum(r.get("cost_usd", 0.0) for r in records)
        avg_tokens = total_tokens / total_requests if total_requests > 0 else 0
        avg_cost = total_cost / total_requests if total_requests > 0 else 0.0
        
        # Get breakdown by query type
        query_types = {}
        for record in records:
            query_type = record["query_type"]
            if query_type not in query_types:
                query_types[query_type] = {
                    "count": 0,
                    "total_tokens": 0,
                    "total_cost_usd": 0.0
                }
            
            query_types[query_type]["count"] += 1
            query_types[query_type]["total_tokens"] += record["total_tokens"]
            query_types[query_type]["total_cost_usd"] += record.get("cost_usd", 0.0)
        
        # Calculate averages for each query type
        for query_type in query_types:
            query_types[query_type]["avg_tokens"] = (
                query_types[query_type]["total_tokens"] / 
                query_types[query_type]["count"]
            )
            query_types[query_type]["avg_cost_usd"] = (
                query_types[query_type]["total_cost_usd"] / 
                query_types[query_type]["count"]
            )
        
        return {
            "total_requests": total_requests,
            "total_tokens": total_tokens,
            "total_cost_usd": round(total_cost, 6),
            "avg_tokens_per_request": avg_tokens,
            "avg_cost_per_request": round(avg_cost, 6),
            "query_type_breakdown": query_types
        }

# Create a singleton instance
_token_monitor = TokenUsageMonitor()

def get_token_monitor():
    """Get the token usage monitor instance"""
    return _token_monitor
