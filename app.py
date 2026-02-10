from collections.abc import Iterator
from typing import Any

import gradio as gr
import ollama

# --- Constants ---

CSS_STYLES = """
    .gradio-container {
        font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
    }
    h1 {
        color: #FF8C00; /* Dark Orange */
        text-align: center;
    }
    /* Button Styling */
    #send-btn {
        background-color: #FF8C00;
        background-image: none; /* Remove gradient */
        border: none;
        color: white;
        font-weight: bold;
        transition: transform 0.1s ease, box-shadow 0.1s ease, background-color 0.2s ease;
    }
    #send-btn:hover {
        background-color: #e67e00; /* Slightly darker orange on hover */
        transform: scale(1.02);
        box-shadow: 0 4px 15px rgba(255, 140, 0, 0.4);
    }
    #send-btn:active {
        transform: scale(0.98);
    }
    #send-btn:disabled, #send-btn[disabled] {
        background-color: #4a4a4a !important;
        color: #888888 !important;
        box-shadow: none;
        transform: none;
        cursor: not-allowed;
    }
    #header-row {
        align-items: center;
        margin-bottom: 1rem;
    }
    #header-title {
        margin-top: 0 !important;
        margin-bottom: 0 !important;
    }
    #header-title h1 {
        margin-top: 0 !important;
        margin-bottom: 0 !important;
        padding-top: 0 !important;
        padding-bottom: 0 !important;
    }
    #model-dropdown {
        min-width: 200px !important;
        width: 30vw !important; 
        max-width: 400px !important; 
    }
    /* Build with Gradio footer */
    footer, .gradio-container footer {
        display: none !important;
        visibility: hidden !important;
        height: 0 !important;
        width: 0 !important;
        overflow: hidden !important;
        position: absolute !important;
        left: -9999px !important;
    }
    .footer {
        display: none !important;
    }
    /* Hide specific elements if footer tag doesn't catch them */
    .show-api, .built-with {
        display: none !important;
    }
    /* Hide settings button only if it is in the footer */
    footer .settings {
        display: none !important;
    }
"""

SYSTEM_PROMPT = "You are Iyokan, a helpful AI assistant. You are currently running on a local Ollama server."

AVATAR_IMAGES = (
    None,
    "https://em-content.zobj.net/source/apple/391/tangerine_1f34a.png",
)

OLLAMA_TOOL_FAMILIES = [
    'qwen2.5', 'qwen3', 'llama3.1', 'mistral-nemo', 'command-r', 'nemotron-3'
]


# --- Helper Functions ---

def sanitize_message_content(content: str | list[Any] | tuple[Any, ...]) -> str:
    """Sanitize message content to ensure it is a string.
    
    Handles Gradio's multimodal format (list of dicts) by extracting text.
    """
    if isinstance(content, list):
        # Extract text parts and join them
        text_parts = [
            part["text"] for part in content 
            if isinstance(part, dict) and "text" in part
        ]
        return "\n".join(text_parts)
    elif isinstance(content, tuple):
        return str(content)
    return str(content)


def format_messages_for_api(history: list[dict[str, str]], current_message: str | None = None) -> list[dict[str, str]]:
    """Format history and current message for the Ollama API."""
    messages_for_api = []
    
    # Add System Prompt
    messages_for_api.append({
        "role": "system", 
        "content": SYSTEM_PROMPT
    })
    
    # Process history
    # Exclude the last item if it's the empty assistant placeholder we just started generating for
    # But checking callsites, usually we call this before or after appending.
    # Let's adhere to the previous logic: iterate over existing history.
    
    for m in history:
        if m.get("role") not in ["user", "assistant", "system"]:
            continue
        
        content = m.get("content")
        
        # Skip empty content if it's not the last one (safety check) or just sanitize everything
        if content is None: 
            continue

        sanitized_content = sanitize_message_content(content)
        messages_for_api.append({"role": m["role"], "content": sanitized_content})

    if current_message:
        messages_for_api.append({"role": "user", "content": current_message})
        
    return messages_for_api


def get_ollama_models() -> list[str]:
    """Retrieve the list of available Ollama models that support tools.

    Returns:
        list[str]: A list of model names. Returns an empty list if an error occurs.
    """
    try:
        models_info = ollama.list()
        all_models = [str(model["model"]) for model in models_info["models"]]
        
        tool_models = []
        for model in all_models:
            try:
                # Check if model supports tools
                # 1. Check template for 'tools' keyword
                # 2. Check known families
                details = ollama.show(model)
                has_tools = False
                
                # Check template
                if hasattr(details, 'template') and details.template:
                    if 'tools' in details.template:
                        has_tools = True
                
                # Check families if template check failed
                if hasattr(details, 'model_info'):
                     family = details.model_info.get('family', '')
                     families = details.model_info.get('families', []) or []
                     
                     if family in OLLAMA_TOOL_FAMILIES or any(f in OLLAMA_TOOL_FAMILIES for f in families):
                         has_tools = True

                # Special case for qwen3-coder as verified
                if "qwen3-coder" in model:
                    has_tools = True

                if has_tools:
                    tool_models.append(model)
            except Exception:
                continue
                
        return tool_models
    except Exception as e:
        print(f"Error fetching models: {e}")
        return []


def main() -> None:
    """Main function to run the Gradio app."""
    with gr.Blocks(title="Iyokan Chat 🍊", css=CSS_STYLES) as demo:
        with gr.Row(elem_id="header-row", equal_height=True):
            with gr.Column(scale=4):
                gr.Markdown("# 🍊 Iyokan Chat", elem_id="header-title")

            model_list = get_ollama_models()
            # Default to gpt-oss:20b if available, else first model
            default_model = "gpt-oss:20b" if "gpt-oss:20b" in model_list else (model_list[0] if model_list else None)
            
            with gr.Column(scale=2, min_width=300): # Container for settings to align properly
                 with gr.Row():
                    model_dropdown = gr.Dropdown(
                        choices=model_list,
                        value=default_model,
                        label=None,
                        show_label=False,
                        container=False,
                        interactive=True,
                        elem_id="model-dropdown",
                        scale=5,
                    )
                    refresh_btn = gr.Button("🔄", size="sm", scale=1, min_width=50)

        def refresh_models() -> gr.Dropdown:
            models = get_ollama_models()
            default = "gpt-oss:20b" if "gpt-oss:20b" in models else (models[0] if models else None)
            return gr.Dropdown(
                choices=models,
                value=default,
            )

        refresh_btn.click(refresh_models, outputs=model_dropdown)
        
        chatbot = gr.Chatbot(
            label="Chat History",
            avatar_images=AVATAR_IMAGES,  # User: Default, Assistant: Orange
            height=600,
        )

        with gr.Row():
            msg_input = gr.Textbox(
                show_label=False,
                placeholder="Type your message here...",
                lines=3,
                container=False,
                scale=4,
                autofocus=True,
            )
            send_btn = gr.Button("Send", elem_id="send-btn", scale=1)


        def interact(
            message: str, history: list[dict[str, str]], model: str
        ) -> Iterator[tuple[list[dict[str, str]], str, object]]:
            """Handle user interaction and yield streaming responses.

            Args:
                message: The user's input message.
                history: The current chat history.
                model: The selected model name.

            Yields:
                Tuple of (updated history, updated input field value, updated button state).
            """
            if not message:
                yield history, "", gr.update()
                return

            if not model:
                history.append(
                    {"role": "assistant", "content": "Please select a model first."}
                )
                yield history, "", gr.update()
                return

            # Append user message
            history.append({"role": "user", "content": message})
            yield history, "" , gr.update(interactive=False) # Clear input immediately and disable button

            # Prepare for assistant response
            history.append({"role": "assistant", "content": ""})

            try:
                full_response = ""
                
                # Prepare messages using helper
                # Note: history[:-1] excludes the empty assistant message we just added
                messages_for_api = format_messages_for_api(history[:-1])
                
                # Stream response from Ollama
                for chunk in ollama.chat(model=model, messages=messages_for_api, stream=True):
                    content = chunk['message']['content']
                    full_response += content
                    history[-1]['content'] = full_response
                    # Update UI with streaming content
                    yield history, "", gr.update(value="Generating...", interactive=False)
                    
            except Exception as e:
                history[-1]['content'] += f"\n\nError: {e}"
                yield history, "", gr.update(value="Send", interactive=True)

            # Final update: Re-enable button
            yield history, "", gr.update(value="Send", interactive=True)

        msg_input.submit(
            interact,
            inputs=[msg_input, chatbot, model_dropdown],
            outputs=[chatbot, msg_input, send_btn],
        )
        send_btn.click(
            interact,
            inputs=[msg_input, chatbot, model_dropdown],
            outputs=[chatbot, msg_input, send_btn],
        )

    demo.launch(css=CSS_STYLES)


if __name__ == "__main__":
    main()
