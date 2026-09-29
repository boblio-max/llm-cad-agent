# AgentCAD — LLM → CAD experiment log (v0.1)

🧪 active research, not a product. the thesis: close the loop between large language models and parametric 3D geometry (CadQuery) — describe a part in English, get back real `.step`-grade geometry code, with the model able to probe errors and fix its own output.

## what's actually built right now

keeping it real about scope: `backend/main.py` (56 lines) is a FastAPI service with `POST /generate` (prompt in, CadQuery code out, via `litellm` on `gpt-3.5-turbo`) plus a `/ws` websocket echo stub. that's the honest v0.1. the bigger vision in the roadmap — self-healing geometry loops, topology introspection, a React/Three.js viewer — isn't implemented yet. run commands + endpoint checks in `CLAUDE.md`.

```bash
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8000
```

## stack

Python (FastAPI, uvicorn, Pydantic), CadQuery for geometry, `litellm` (+`g4f`) for model access. lab notebook energy — experiments first, product later.
