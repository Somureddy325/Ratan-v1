"""
Test suite for AstrologyAssistant (OpenAI astrology-only assistant).
Verifies that the assistant responds to astrology questions and politely refuses non-astrology questions.
"""
import pytest
from app.services.openai.astrology_assistant import AstrologyAssistant

@pytest.mark.asyncio
async def test_astrology_question():
    assistant = AstrologyAssistant()
    response = assistant.ask("What does my sun sign mean?")
    print("Astrology Q Response:", response)
    assert "sun sign" in response.lower() or "astrology" in response.lower()

@pytest.mark.asyncio
async def test_non_astrology_question():
    assistant = AstrologyAssistant()
    response = assistant.ask("What is the capital of France?")
    print("Non-Astrology Q Response:", response)
    assert "astrology" in response.lower() or "not able" in response.lower() or "cannot answer" in response.lower()

@pytest.mark.asyncio
async def test_multi_turn_conversation():
    assistant = AstrologyAssistant()
    messages = [
        {"role": "user", "content": "What does my sun sign mean?"},
        {"role": "assistant", "content": "Your sun sign represents your core identity and ego in astrology."},
        {"role": "user", "content": "How does that affect my career?"}
    ]
    response = assistant.ask_multi_turn(messages)
    print("Multi-turn Response:", response)
    assert "career" in response.lower() or "sun sign" in response.lower() or "astrology" in response.lower()
