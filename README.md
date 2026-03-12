# 🧪 AgentCAD (Experiment Log v0.1)

⚠️ **Status: Active Research / Testing Phase**  
*This is not a finished product. It is a series of experiments in closing the loop between Large Language Models and parametric 3D geometry engine (CadQuery).*

---

## 🧬 Project Thesis

Can an AI reason through 3D space like an engineer? Most current "AI CAD" tools are simple text-to-code generators. **AgentCAD** is an experiment to see if we can give an AI **Agency** by allowing it to:
1. **Probe**: Execute code and inspect the resulting 3D topology.
2. **React**: Interpret errors from the geometry engine to understand why a fillet or boolean failed.
3. **Iterate**: Automatically refactor its own code until the geometric constraints are met.

## 🔬 Core Experiments

- **Self-Healing Loop**: Automated retry-logic where the LLM is the "debugger" for the Python CAD kernel.
- **Geometric Introspection**: Tools for the agent to measure its own 3D outputs (volume, interferance, surface area) to verify its work.
- **Human-in-the-Loop Interactivity**: Testing how users can "point" at 3D objects to guide the agent's next move.

## 🛠️ Internal Stack (Lab Environment)

- **Execution Kernel**: CadQuery + OpenCascade.
- **Control Plane**: FastAPI & WebSockets.
- **Observation Deck**: React + Three.js + Fiber (Experimental Viewer).
- **Reasoning Engines**: GPT-4, Claude-3.5 (via `litellm` / `g4f`).

## ☣️ Usage Warnings

- **Unstable**: The agent may get stuck in logic loops.
- **Beta Code**: Scripts are executed in a local sandbox; ensure your environment is configured for experimental code execution.
- **Active Iteration**: The architecture of this project changes daily as we discover new ways to improve agentic reasoning.

---
*“Exploring the boundary between human intent and machine-generated matter.”*
