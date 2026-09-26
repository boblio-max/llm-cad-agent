# AgentCAD

AgentCAD is an active research project that closes the loop between Large Language Models and parametric 3D geometry (CadQuery). The AI is given *agency*: it can probe generated 3D topology, interpret errors from the geometry engine, and refactor its own code until geometric constraints are met. A FastAPI + WebSocket backend serves a React/Three.js observation deck and dispatches prompts to GPT-4 / Claude via `litellm` or `g4f`.

## Build / Test / Lint Commands

- Install: `pip install -r backend/requirements.txt`
- Build: `cd backend && python main.py` (boots FastAPI; no separate build step)
- Test: no automated tests are wired in yet — verify endpoints manually with the API at `/generate` and `/ws`
- Lint: not configured
- Dev / run: `uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000`

## Code Style Rules

- Language/version: Python 3.10+ (FastAPI async, type hints via Pydantic)
- Paradigm: FastAPI async route handlers; one module currently (`backend/main.py`)
- Types: explicit (Pydantic models like `PromptRequest`)
- Formatting: no formatter configured; existing code is PEP 8
- Imports / module style: standard `import`; relative to backend package root
- Dependencies: `fastapi`, `uvicorn`, `websockets`, `cadquery`, `litellm`, `g4f`, `pydantic` (see `backend/requirements.txt`)

## Verification Criteria

Before claiming any task done, Claude MUST:
1. Start the backend with `uvicorn backend.main:app --reload` and confirm the server boots without tracebacks.
2. Hit `POST /generate` with a sample prompt and confirm a 200 JSON response is returned.
3. Confirm `pip install -r backend/requirements.txt` succeeds in a clean virtualenv.
4. Report the exact commands run and their outcomes in the final message.

## GitHub account rule (AGENCY-ACCOUNT-RULE)
This folder is a PERSONAL project of boblio-max. For ANY GitHub operation
(gh commands, git push/pull, releases), the active account MUST be
`boblio-max` — NEVER the Storefront Web agency account.
Check first: `gh auth status`. If another account is active, run
`gh auth switch --user boblio-max` before proceeding.
