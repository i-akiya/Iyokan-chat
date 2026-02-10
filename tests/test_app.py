import sys
import os
from unittest.mock import MagicMock, patch

import pytest

# Add parent directory to path to import app
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import sanitize_message_content, format_messages_for_api, get_ollama_models, SYSTEM_PROMPT

# --- sanitize_message_content Tests ---

def test_sanitize_message_content_string():
    assert sanitize_message_content("hello") == "hello"

def test_sanitize_message_content_list_of_dicts():
    content = [
        {"type": "text", "text": "hello"},
        {"type": "image", "image": "base64..."}, # Should be ignored
        {"type": "text", "text": " world"}
    ]
    # Expects joined text
    assert sanitize_message_content(content) == "hello\n world"

def test_sanitize_message_content_empty_list():
    assert sanitize_message_content([]) == ""

def test_sanitize_message_content_tuple():
    content = ("hello", "world")
    assert sanitize_message_content(content) == "('hello', 'world')"

# --- format_messages_for_api Tests ---

def test_format_messages_add_system_prompt():
    messages = format_messages_for_api([])
    assert len(messages) == 1
    assert messages[0]["role"] == "system"
    assert messages[0]["content"] == SYSTEM_PROMPT

def test_format_messages_history_conversion():
    history = [
        {"role": "user", "content": "hello"},
        {"role": "assistant", "content": "hi"}
    ]
    messages = format_messages_for_api(history)
    assert len(messages) == 3 # System + User + Assistant
    assert messages[1]["role"] == "user"
    assert messages[1]["content"] == "hello"
    assert messages[2]["role"] == "assistant"
    assert messages[2]["content"] == "hi"

def test_format_messages_with_current_message():
    messages = format_messages_for_api([], current_message="new message")
    assert len(messages) == 2 # System + Current
    assert messages[1]["role"] == "user"
    assert messages[1]["content"] == "new message"

def test_format_messages_sanitize_history():
    history = [
        {"role": "user", "content": [{"text": "multimodal"}]}
    ]
    messages = format_messages_for_api(history)
    assert messages[1]["content"] == "multimodal"

def test_format_messages_filter_invalid_roles():
    history = [
        {"role": "invalid", "content": "ignore me"}
    ]
    messages = format_messages_for_api(history)
    assert len(messages) == 1 # Only system prompt

# --- get_ollama_models Tests ---

@patch("ollama.list")
@patch("ollama.show")
def test_get_ollama_models_filter(mock_show, mock_list):
    # Mock list response
    mock_list.return_value = {
        "models": [
            {"model": "qwen2.5:14b"},
            {"model": "custom-model"},
            {"model": "no-tools-model"}
        ]
    }

    # Mock show response for each model
    def side_effect(model):
        if model == "qwen2.5:14b":
            # Supposed to work via tool family list
            mock_d = MagicMock()
            mock_d.model_info = {"family": "qwen2.5"}
            return mock_d
        elif model == "custom-model":
            # Works via template
            mock_d = MagicMock()
            mock_d.template = "{{ tools }}"
            return mock_d
        else:
            # No tools
            mock_d = MagicMock()
            mock_d.template = ""
            mock_d.model_info = {}
            return mock_d

    mock_show.side_effect = side_effect

    models = get_ollama_models()
    assert "qwen2.5:14b" in models
    assert "custom-model" in models
    assert "no-tools-model" not in models
