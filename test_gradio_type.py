import gradio as gr
try:
    gr.Chatbot(type="messages")
    print("Success: type='messages' supported")
except TypeError as e:
    print(f"Failure: {e}")
except Exception as e:
    print(f"Error: {e}")
