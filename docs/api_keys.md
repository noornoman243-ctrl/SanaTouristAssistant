Where to set API keys for this project

Primary key: `OPENROUTER_API_KEY`

Options:

- Environment variable (recommended):
  - Linux / macOS (bash):
    export OPENROUTER_API_KEY="sk-..."
  - Windows PowerShell (temporary for session):
    $env:OPENROUTER_API_KEY = "sk-..."
  - Windows persistent (PowerShell):
    setx OPENROUTER_API_KEY "sk-..."

- .env file at project root (requires `python-dotenv`):
  Create a file named `.env` with the line:
    OPENROUTER_API_KEY=sk-...

- Docker: pass as build-time or runtime env var:
  docker run -e OPENROUTER_API_KEY="sk-..." ...

Notes:
- The code reads `OPENROUTER_API_KEY` in `embedding/embedder.py` via `os.environ` and constructs the OpenRouter/OpenAI-compatible client.
- `ui/app.py` uses the same client factory; ensure you restart the Flask server after changing environment variables.
- Do not commit keys to source control. Use CI/CD secrets or OS-level environment variables for production.
