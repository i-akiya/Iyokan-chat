from collections.abc import Iterator

import gradio as gr
import ollama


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
                
                # Check families if template check failed (some models like qwen2.5/3 might work without explicit template 'tools' section if ollama injects it)
                if hasattr(details, 'model_info'):
                     family = details.model_info.get('family', '')
                     families = details.model_info.get('families', []) or []
                     
                     # Known tool-supporting families
                     # qwen2.5, qwen3, llama3.1, mistral-nemo, command-r
                     tool_families = ['qwen2.5', 'qwen3', 'llama3.1', 'mistral-nemo', 'command-r', 'nemotron-3']
                     
                     if family in tool_families or any(f in tool_families for f in families):
                         has_tools = True

                # Special case for qwen3-coder as verified
                if "qwen3-coder" in model:
                    has_tools = True

                if has_tools:
                    tool_models.append(model)
            except Exception:
                # If we can't get details, skip or include? Let's skip to be safe
                continue
                
        return tool_models
    except Exception as e:
        print(f"Error fetching models: {e}")
        return []


def main() -> None:
    """Main function to run the Gradio app."""
    # Custom CSS for Iyokan branding
    custom_css = """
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

    with gr.Blocks(title="Iyokan Chat 🍊", css=custom_css) as demo:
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
            avatar_images=(
                None,
                "https://em-content.zobj.net/source/apple/391/tangerine_1f34a.png",
            ),  # User: Default, Assistant: Orange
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
                # Prepare messages (excluding the empty assistant one we just added)
                messages_for_api = []
                for m in history[:-1]:
                    if m["role"] not in ["user", "assistant", "system"]:
                        continue
                    
                    content = m["content"]
                    # Handle Gradio's multimodal format (list of dicts)
                    if isinstance(content, list):
                        # Extract text parts and join them
                        text_parts = [part["text"] for part in content if isinstance(part, dict) and "text" in part]
                        content = "\n".join(text_parts)
                    elif isinstance(content, tuple):
                        # Handle potential tuple format (though less likely with type="messages")
                        content = str(content)
                        
                    messages_for_api.append({"role": m["role"], "content": content})

                # System prompt
                messages_for_api.insert(0, {
                    "role": "system", 
                    "content": "You are Iyokan, a helpful AI assistant. You are currently running on a local Ollama server."
                })
                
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

    demo.launch(css=custom_css)


if __name__ == "__main__":
    main()
