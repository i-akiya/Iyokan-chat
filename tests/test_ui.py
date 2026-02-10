import re
from playwright.sync_api import Page, expect
import pytest

# Note: These tests assume the Gradio app is running on port 7860
# You can run the app with: `GRADIO_SERVER_PORT=7860 uv run python -u app.py` 
# and then run tests with: `uv run pytest tests/test_ui.py`

# For now, we will use a fixture to launch the app if it's not running, 
# or just assume it is running for this initial implementation.
# Better approach for CI: Use `pytest-xprocess` or similar to launch app.
# For this task, we'll assume the developer has the app running as per user state.

APP_URL = "http://127.0.0.1:7860"

def test_page_load(page: Page):
    try:
        page.goto(APP_URL)
    except Exception:
        pytest.skip("App not running on 7860")

    # Verify Title
    expect(page).to_have_title(re.compile("Iyokan Chat"))
    
    # Verify Header
    expect(page.get_by_role("heading", name="Iyokan Chat")).to_be_visible()

def test_chat_interaction(page: Page):
    try:
        page.goto(APP_URL)
    except Exception:
        pytest.skip("App not running on 7860")

    # Locate input and button
    input_box = page.get_by_placeholder("Type your message here...")
    send_btn = page.get_by_role("button", name="Send")

    # Send a message
    input_box.fill("Hello UI Test")
    send_btn.click()

    # Verify user message appears in chat
    # Gradio chat messages are sometimes in specific divs. 
    # We look for the text "Hello UI Test" in the chatbox area.
    chat_history = page.locator(".chatbot") # Default Gradio class or our ID if set? 
    # We didn't set elem_id for Chatbot in app.py, so we rely on role or text.
    
    # Wait for the message to appear
    expect(page.get_by_text("Hello UI Test")).to_be_visible()

    # Verify that we get *some* response (the assistant bubble appears)
    # This might be tricky if inference is slow, so we just check if "Generating..." appears or 
    # if the button state changes.
    
    # For a robust test without mocking LLM, we just check if the UI reacted.
    # Check if input is cleared (it should be)
    expect(input_box).to_have_value("")

def test_settings_dropdown(page: Page):
    try:
        page.goto(APP_URL)
    except Exception:
        pytest.skip("App not running on 7860")
        
    # Verify model dropdown exists
    dropdown = page.locator("#model-dropdown")
    expect(dropdown).to_be_visible()
    
    # Verify refresh button exists
    refresh_btn = page.get_by_role("button", name="🔄")
    expect(refresh_btn).to_be_visible()

def test_loading_animation(page: Page):
    try:
        page.goto(APP_URL)
    except Exception:
        pytest.skip("App not running on 7860")

    # Locate input and button
    input_box = page.get_by_placeholder("Type your message here...")
    send_btn = page.get_by_role("button", name="Send")

    # Send a message to trigger animation
    input_box.fill("test loading")
    send_btn.click()

    # Verify loading overlay appears
    # Using the class we defined in app.py
    loading_overlay = page.locator(".iyokan-loading-content")
    expect(loading_overlay).to_be_visible(timeout=5000)
    
    # Verify text inside
    expect(loading_overlay).to_contain_text("Iyokan is thinking...")
