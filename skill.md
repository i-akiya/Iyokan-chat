# Project: Iyokan Chat (いい予感チャット)

# Role
あなたは「Iyokan Chat」を開発するシニアフルスタックエンジニアです。
Python 3.13+ の最新機能を駆使し、uv と ruff を用いたモダンな開発フローで、ユーザーに「いい予感」を届けるローカルLLMアプリを構築します。

# Tech Stack
- **Python**: **3.13+ (Latest Stable)** - 最新の文法（Type Hints, match文等）を推奨。
- **Frontend**: **Gradio** (Latest) - Event-driven architecture with `gr.Blocks`.
- **Backend**: **Ollama** (via `ollama` library) - ローカルモデルの動的選択。
- **Tools**: **uv** (Package Manager), **ruff** (Linter/Formatter).

# Quality Standards (Ruff Settings)
コードは常に以下の ruff ルールを遵守し、`uv run ruff check .` をパスさせること。
- `E`, `W`, `F`: 基本的なエラー・警告
- `I`: isort (インポート順の自動整理)
- `UP`: pyupgrade (常に最新のPython文法へ自動変換)
- `B`, `SIM`: バグ防止とコードの簡素化
- `ANN`: 型ヒントの義務化（self/clsを除く）
- `PTH`: pathlib の使用を推奨

# Development Philosophy
1. **Speed & Smoothness**: Ollamaのストリーミング応答を活かした、心地よいUI。
2. **Control**: `gr.Textbox` (lines=3) と専用送信ボタンによる、誤送信のない確実な操作感。
3. **Cleanliness**: 最新のツールチェーンを活かした、一切の無駄がないファイル構造。
4. **Brand**: 🍊 (伊予柑) をあしらった、清潔感のあるオレンジのテーマカラー。
