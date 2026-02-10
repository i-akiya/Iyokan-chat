from gradio_client import Client

def test_tool():
    try:
        client = Client("http://127.0.0.1:7860")
        
        # Get available models first to be safe
        # The refresh button calls refresh_models, maybe I can use that?
        # Or just guess. Let's try 'llama3.2:latest' or 'qwen2.5:32b'
        
        # We need to find the api_name for 'interact'. 
        # Since I didn't set api_name in app.py, Gradio assigns one (usually /predict).
        # But click event on button might not have a simple named endpoint unless specified.
        # However, checking the view_api() might help.
        
        print("API Info:")
        client.view_api()
        
        # Let's try to call the predict endpoint corresponding to the send button.
        # It takes message, history, model.
        # History is list of [user, bot] pairs (list of lists) or list of dicts? 
        # Gradio chatbot expects list of [user, bot] usually, but I typed it as list[dict] in python?
        # Wait, the app.py type hint says `history: list[dict[str, str]]`.
        # But Gradio's Chatbot component *usually* works with list of lists [user_msg, bot_msg].
        # However, type="messages" (which I removed!) uses list of dicts.
        # I removed type="messages" to fix the TypeError in Step 143/68.
        # If I removed type="messages", then `gr.Chatbot` expects list of lists `[[u,b], [u,b]]`.
        # BUT `app.py` logic `history.append({"role": "user", ...})` implies it Expects list of dicts!
        
        # CRITICAL: If I removed `type="messages"`, `gr.Chatbot` defaults to the standard format (list of tuples/lists).
        # But my code treats `history` as a list of dicts: `history.append({"role": "user"...})`.
        # This will causing a crash in `app.py` or Gradio!
        # "TypeError: Chatbot.__init__() got an unexpected keyword argument 'type'" was due to Gradio 6.5.1 incompatibility?
        # Actually `type="messages"` IS the new way (or old way?). 
        # Gradio 5.x/6.x `type="messages"` handles OpenAI-style history.
        # IF I removed it, I might have broken the history format if the code still assumes dicts.
        
        # Let's verify `app.py` code again.
        # `history: list[dict[str, str]]` type hint.
        # Codes does `history.append(...)`.
        
        # If I send a list of dicts to a standard Chatbot, it might fail to render, or Gradio might error.
        # This might be why user said "shiranui tool is not used" -> maybe the app is erroring out on header/history before even calling tool?
        
        # Let's try to send a request and see if it errors.
        
        result = client.predict(
            message="What is the latest SDTM version?",
            history=[],
            model="llama3.2:latest", 
            api_name="/interact" # I need to check if this exists or use fn_index
        )
        print(result)
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_tool()
