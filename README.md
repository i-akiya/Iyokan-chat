# Iyokan Chat 🍊

A local LLM chat interface powered by [Ollama](https://ollama.com/) and [Gradio](https://www.gradio.app/).
Designed with a clean, orange-themed UI ("Iyokan" means "good premonition" and is also a type of Japanese citrus).

## Features
- **Modern UI**: Built with Gradio using `gr.Blocks`.
- **Streaming Responses**: Real-time token streaming from Ollama models.
- **Multi-line Input**: Press `Enter` for a new line; use the **Send** button to submit.
- **Model Selection**: Switch between available Ollama models easily.

## Prerequisites
- **Python 3.13+**
- **[uv](https://github.com/astral-sh/uv)** (recommended for dependency management)
- **[Ollama](https://ollama.com/)** running locally

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/i-akiya/Iyokan-chat.git
   cd Iyokan-chat
   ```

2. Install dependencies:
   ```bash
   uv sync
   ```

## Usage

Run the application:

```bash
uv run app.py
```

Or with hot reloading (recommended for development):

```bash
uv run gradio app.py
```

Open your browser at `http://127.0.0.1:7860`.