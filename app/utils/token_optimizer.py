import logging
import tiktoken
from typing import Dict, Any, List, Optional, Tuple
from app.core.config import settings


logger = logging.getLogger(__name__)


class TokenOptimizer:
    """
    Utility for optimizing token usage in OpenAI API calls
    """
    def __init__(self, model: str = OPENAI_MODEL):
        self.model = model
        try:
            self.encoding = tiktoken.encoding_for_model(model)
        except KeyError:
            logger.warning(f"Model {model} not found. Using cl100k_base encoding.")
            self.encoding = tiktoken.get_encoding("cl100k_base")
    
    def count_tokens(self, text: str) -> int:
        """
        Count the number of tokens in a text string
        """
        try:
            tokens = self.encoding.encode(text)
            return len(tokens)
        except Exception as e:
            logger.error(f"Error counting tokens: {str(e)}")
            # Fallback to rough estimation
            return len(text) // 4  # Rough estimate of 4 chars per token
    
    def truncate_text(self, text: str, max_tokens: int) -> str:
        """
        Truncate text to fit within max_tokens
        """
        try:
            tokens = self.encoding.encode(text)
            if len(tokens) <= max_tokens:
                return text
            
            truncated_tokens = tokens[:max_tokens]
            return self.encoding.decode(truncated_tokens)
        except Exception as e:
            logger.error(f"Error truncating text: {str(e)}")
            # Fallback to rough truncation
            if len(text) <= max_tokens * 4:  # Rough estimate
                return text
            return text[:max_tokens * 4] + "..."
    
    def optimize_conversation_history(self, messages: List[Dict[str, Any]], max_tokens: int) -> List[Dict[str, Any]]:
        """
        Optimize conversation history to fit within max_tokens
        """
        try:
            # Count tokens in each message
            message_tokens = []
            for message in messages:
                content = message.get("content", "")
                role = message.get("role", "user")
                tokens = self.count_tokens(f"{role}: {content}")
                message_tokens.append((message, tokens))
            
            # Calculate total tokens
            total_tokens = sum(tokens for _, tokens in message_tokens)
            
            # If we're under the limit, return all messages
            if total_tokens <= max_tokens:
                return messages
            
            # Otherwise, we need to truncate
            # Keep the most recent messages, and truncate older ones
            optimized_messages = []
            remaining_tokens = max_tokens
            
            # Always include the system message if present
            system_messages = [m for m, _ in message_tokens if m.get("role") == "system"]
            for system_message in system_messages:
                system_tokens = next(tokens for msg, tokens in message_tokens if msg == system_message)
                if remaining_tokens >= system_tokens:
                    optimized_messages.append(system_message)
                    remaining_tokens -= system_tokens
            
            # Add most recent messages first
            for message, tokens in reversed(message_tokens):
                if message.get("role") == "system":
                    continue  # Already handled
                
                if remaining_tokens >= tokens:
                    optimized_messages.insert(0, message)
                    remaining_tokens -= tokens
                else:
                    # Truncate this message to fit
                    content = message.get("content", "")
                    truncated_content = self.truncate_text(content, remaining_tokens - 5)  # Leave room for role
                    truncated_message = message.copy()
                    truncated_message["content"] = truncated_content
                    optimized_messages.insert(0, truncated_message)
                    break
            
            return optimized_messages
        except Exception as e:
            logger.error(f"Error optimizing conversation history: {str(e)}")
            # Fallback to returning the most recent messages
            return messages[-5:]
    
    def optimize_chart_context(self, chart_data: Dict[str, Any], query_type: Optional[str] = None, max_tokens: int = MAX_CHART_TOKENS) -> Dict[str, Any]:
        """
        Optimize chart data to fit within max_tokens
        This is a placeholder - actual implementation would depend on chart structure
        """
        try:
            # For now, just return the chart data as-is
            # In a real implementation, this would extract only the most relevant parts
            return chart_data
        except Exception as e:
            logger.error(f"Error optimizing chart context: {str(e)}")
            return chart_data


def get_token_optimizer(model: str = OPENAI_MODEL) -> TokenOptimizer:
    """
    Get a token optimizer instance
    """
    return TokenOptimizer(model)
