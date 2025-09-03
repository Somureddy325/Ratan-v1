import pytest
import asyncio
from app.services.session.bootstrap import initialize_session
from app.services.openai.astrology_assistant import (
    start_assistant_thread_with_chart_context,
    ask_in_thread
)

@pytest.mark.asyncio
async def test_assistant_thread_flow(capfd):
    """
    Integration test: Starts a new thread with chart context, asks an initial and a follow-up question, and prints the assistant's answers.
    """
    user_id = "4bb66ab8-a7c2-4859-b4b2-ce088fe54105"
    # Get natal, transit, derived, and dashas chart data using session bootstrap
    session_data = await initialize_session(user_id)
    natal = session_data.get("natal_interpreted", {})
    transit = session_data.get("transit_interpreted", {})
    derived = session_data.get("derived_interpreted", {})
    dashas = session_data.get("dashas", [])

    # Start a new assistant thread with chart context and initial question
    initial_question = "What does my chart say about my career prospects this year?"
    thread_info = await start_assistant_thread_with_chart_context(
        user_id=user_id,
        question=initial_question,
        natal=natal,
        transit=transit,
        derived=derived,  # Include derived data
        dashas=dashas,    # Include dashas data
        conversation_title="Threaded Career Inquiry"
    )
    thread_id = thread_info["thread_id"]
    print(f"Thread started. Thread ID: {thread_id}")
    print(f"Transit is {transit}")
    print(f"Natal is {natal}")
    print(f"Derived is {derived}")
    print(f"Dashas are {dashas}")

    print("Assistant reply to initial question:")
    print(thread_info["assistant_response"])

    # Capture and display all output
    out, _ = capfd.readouterr()
    print(out)
