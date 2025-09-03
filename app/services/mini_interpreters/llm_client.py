import logging
from openai import OpenAI
from app.core.config import settings
from typing import Optional
from app.services.token_monitor import get_token_monitor  # Move import here

logger = logging.getLogger(__name__)

class LLMClient:
    """Wrapper for OpenAI GPT-4o mini API calls."""
    
    def __init__(self):
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = getattr(settings, 'OPENAI_MINI_MODEL', 'gpt-4o-mini')
        logger.info(f"LLMClient initialized with model: {self.model}")

    async def call_gpt4o_mini(
        self, 
        prompt: str, 
        system_prompt: Optional[str] = None, 
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
        user_id: Optional[str] = None,
        assistant_id: Optional[str] = None,
        chart_type: Optional[str] = None
    ) -> str:
        """
        Call GPT-4o mini with the given prompt.
        
        Args:
            prompt: The user prompt
            system_prompt: Optional system prompt
            temperature: Sampling temperature (0-1)
            max_tokens: Maximum tokens to generate (None for unlimited)
            user_id: User ID for token tracking
            assistant_id: Assistant ID for tracking
            chart_type: Chart type for categorization (e.g., "d9", "natal")
            
        Returns:
            The AI response as a string
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            logger.info(f"Calling GPT-4o mini with {len(messages)} messages")
            if user_id:
                logger.info(f"Token tracking enabled for user {user_id}, chart_type: {chart_type}, assistant: {assistant_id}")
                
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens  # None for unlimited, or specific value
            )
            
            content = response.choices[0].message.content.strip()
            logger.info(f"GPT-4o mini response received (length: {len(content)})")
            
            # Extract and log token usage if user_id is provided
            usage = getattr(response, 'usage', None)  # Safe attribute access
            if usage and user_id:
                try:
                    monitor = get_token_monitor()  # Use direct import instead of dynamic import
                    monitor.log_usage(
                        user_id=user_id,
                        query_type=chart_type or "mini_interpreter",
                        prompt_tokens=usage.prompt_tokens,
                        completion_tokens=usage.completion_tokens,
                        total_tokens=usage.total_tokens,
                        was_cached=False,
                        query=f"Chart interpretation: {chart_type}" if chart_type else "Chart interpretation",
                        model=self.model
                    )
                    logger.info(f"Token usage logged: {usage.total_tokens} tokens (${monitor.calculate_cost(usage.prompt_tokens, usage.completion_tokens, self.model):.6f}) for user {user_id}")
                except Exception as e:
                    logger.warning(f"Failed to log token usage: {str(e)}")
            elif user_id and not usage:
                logger.warning("OpenAI response missing usage data - token tracking unavailable")
            elif not user_id:
                logger.warning("No user_id provided - token tracking disabled")
            
            return content
            
        except Exception as e:
            logger.error(f"GPT-4o mini request failed: {str(e)}")
            raise RuntimeError(f"GPT-4o mini request failed: {str(e)}")

# Global instance
llm_client = LLMClient()

async def call_gpt4o_mini(
    prompt: str,
    system_prompt: Optional[str] = None,  # Corrected type hint
    temperature: float = 0.2,
    max_tokens: Optional[int] = None,  # Unlimited tokens by default
    user_id: Optional[str] = None,
    assistant_id: Optional[str] = None,
    chart_type: Optional[str] = None
) -> str:
    """Convenience function for calling GPT-4o mini."""
    return await llm_client.call_gpt4o_mini(
        prompt=prompt,  # Use keyword arguments for clarity
        system_prompt=system_prompt,
        temperature=temperature,
        max_tokens=max_tokens,  # Pass the parameter
        user_id=user_id,
        assistant_id=assistant_id,
        chart_type=chart_type
    )