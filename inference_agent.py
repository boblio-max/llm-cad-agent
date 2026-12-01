from pathlib import Path

from base_agent import run_opencode

_PROMPT_PATH = Path(__file__).resolve().parent / "inference_prompt.txt"

try:
    with open(_PROMPT_PATH, "r", encoding="utf-8") as f:
        inference_prompt = f.read()
except FileNotFoundError:
    raise RuntimeError(
        f"inference prompt file not found: {_PROMPT_PATH}. "
        "Make sure inference_prompt.txt lives next to inference_agent.py."
    )


def infer(
    prompt: str,
    model: str | None = None,
    auto_approve: bool = False,
    archived: bool = True,
    backend: str = "opencode",
    provider: str | None = None,
) -> str:
    """
    Infers the output for a given prompt using the OpenCode tool (or g4f).

    Args:
        prompt (str): The input prompt to be processed.
        model (str | None): Optional. The model to use for inference.
        auto_approve (bool): Optional. If True, automatically approve tool permissions.
        archived (bool): Optional. If True, keep automated runs out of your active session list.
        backend (str): Optional. "opencode" or "g4f". Defaults to "opencode".
        provider (str): Optional g4f provider name (e.g. "ChatGpt"). Defaults to "ChatGpt".

    Returns:
        str: The output from the OpenCode tool after processing the prompt.
    """
    full_prompt = inference_prompt + "\n\nUSER:\n" + prompt
    return run_opencode(
        full_prompt,
        model=model,
        auto_approve=auto_approve,
        archived=archived,
        backend=backend,
        provider=provider,
    )
