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
    #Header title styles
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
    /* Loading Overlay */
    .iyokan-loading-container {
        position: relative !important; /* Ensure this is the reference for absolute positioning */
    }
    /* Force the HTML container to not take up space */
    #loading-overlay {
        height: 0 !important;
        min_height: 0 !important;
        overflow: visible !important;
        border: none !important;
        margin: 0 !important;
        padding: 0 !important;
        position: absolute !important;
        top: 0 !important;
        left: 0 !important;
        width: 100% !important;
        height: 100% !important;
        pointer-events: none !important;
        z-index: 1000 !important;
    }
    .iyokan-loading-content {
        position: absolute;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        background-color: rgba(255, 255, 255, 0.95); /* More opaque */
        padding: 24px;
        border-radius: 16px;
        box-shadow: 0 10px 25px rgba(0,0,0,0.15); /* Stronger shadow */
        pointer-events: auto; /* Allow blocking clicks on the card itself */
        min-width: 200px;
    }
    .iyokan-loading-icon {
        font-size: 3.5rem;
        margin-bottom: 12px;
        animation: bounce 1s infinite cubic-bezier(0.28, 0.84, 0.42, 1);
    }
    .iyokan-loading-text {
        font-weight: bold;
        color: #FF8C00;
        font-size: 1.1rem;
        text-align: center;
        font-family: 'Helvetica Neue', sans-serif;
    }
    @keyframes bounce {
        0%, 100% { transform: translateY(0); }
        50% { transform: translateY(-12px); }
    }
    /* Hide footer */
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
    .show-api, .built-with {
        display: none !important;
    }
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
    for m in history:
        if m.get("role") not in ["user", "assistant", "system"]:
            continue
        
        content = m.get("content")
        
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
                details = ollama.show(model)
                has_tools = False
                
                if hasattr(details, 'template') and details.template:
                    if 'tools' in details.template:
                        has_tools = True
                
                if hasattr(details, 'model_info'):
                     family = details.model_info.get('family', '')
                     families = details.model_info.get('families', []) or []
                     
                     if family in OLLAMA_TOOL_FAMILIES or any(f in OLLAMA_TOOL_FAMILIES for f in families):
                         has_tools = True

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
            default_model = "gpt-oss:20b" if "gpt-oss:20b" in model_list else (model_list[0] if model_list else None)
            
            with gr.Column(scale=2, min_width=300):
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
        
        # Chatbot Area with Loading Overlay
        with gr.Group(elem_classes="iyokan-loading-container"):
            chatbot = gr.Chatbot(
                label="Chat History",
                avatar_images=AVATAR_IMAGES,
                height=600,
            )
            # Hidden Loading Animation
            loading_html = gr.HTML(
                """
                <div class="iyokan-loading-content">
                    <div class="iyokan-loading-icon">🍊</div>
                    <div class="iyokan-loading-text">Iyokan is thinking...</div>
                </div>
                """,
                visible=False,
                elem_id="loading-overlay"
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
        ) -> Iterator[tuple[list[dict[str, str]], str, object, object]]:
            """Handle user interaction and yield streaming responses.

            Args:
                message: The user's input message.
                history: The current chat history.
                model: The selected model name.

            Yields:
                Tuple of (updated history, updated input, updated button, updated loading icon).
            """
            if not message:
                yield history, "", gr.update(), gr.update(visible=False)
                return

            if not model:
                history.append(
                    {"role": "assistant", "content": "Please select a model first."}
                )
                yield history, "", gr.update(), gr.update(visible=False)
                return

            # Append user message
            history.append({"role": "user", "content": message})
            # Show loading icon immediately
            yield history, "" , gr.update(interactive=False), gr.update(visible=True) 

            # Prepare for assistant response
            history.append({"role": "assistant", "content": ""})

            try:
                full_response = ""
                messages_for_api = format_messages_for_api(history[:-1])
                
                # Stream response from Ollama
                for chunk in ollama.chat(model=model, messages=messages_for_api, stream=True):
                    content = chunk['message']['content']
                    full_response += content
                    history[-1]['content'] = full_response
                    
                    # Keep showing loading icon while streaming (or hide it once streaming starts? User asked for "running")
                    # PROMPT: "LLMが実行中はそれがわかるようなアニメーションアイコンをChat Historyの中央に表示してください"
                    # Usually "Generating" overlay stays until done, or maybe just until first token? 
                    # Let's keep it visible but maybe move it or just keep it since it's an overlay. 
                    # Actually, if it's an overlay, it might block reading the stream.
                    # Text says "Iyokan is thinking...". 
                    # Maybe we should hide it once streaming starts to allow reading? 
                    # Or maybe the request implies a waiting state?
                    # "LLMが実行中" implies the whole duration. But blocking text is bad.
                    # Let's make the background semi-transparent so user can see text appearing behind it?
                    # Or better: The request likely implies "While thinking/generating". 
                    # IF the overlay blocks the view, it's bad UX. 
                    # Let's keep it visible for now as requested, but maybe I will make it vanish on first token if I could?
                    # No, user asked for "while running". Let's stick to the request. 
                    # I'll check the CSS I wrote: `rgba(255, 255, 255, 0.8)` background. It's readable but overlaying.
                    
                    yield history, "", gr.update(value="Generating...", interactive=False), gr.update(visible=True)
                    
            except Exception as e:
                history[-1]['content'] += f"\n\nError: {e}"
                yield history, "", gr.update(value="Send", interactive=True), gr.update(visible=False)

            # Final update: Re-enable button and HIDE loading icon
            yield history, "", gr.update(value="Send", interactive=True), gr.update(visible=False)

        msg_input.submit(
            interact,
            inputs=[msg_input, chatbot, model_dropdown],
            outputs=[chatbot, msg_input, send_btn, loading_html], # Added loading_html
        )
        send_btn.click(
            interact,
            inputs=[msg_input, chatbot, model_dropdown],
            outputs=[chatbot, msg_input, send_btn, loading_html], # Added loading_html
        )

    demo.launch(css=CSS_STYLES)


if __name__ == "__main__":
    main()
