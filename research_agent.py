from pathlib import Path

from base_agent import run_opencode
from research_doc import write_research_doc

_PROMPT_PATH = Path(__file__).resolve().parent / "research_prompt.txt"

try:
    with open(_PROMPT_PATH, "r", encoding="utf-8") as f:
        research_prompt = f.read()
except FileNotFoundError:
    raise RuntimeError(
        f"research prompt file not found: {_PROMPT_PATH}. "
        "Make sure research_prompt.txt lives next to research_agent.py."
    )


def research(
    inference_output: str,
    model: str | None = None,
    auto_approve: bool = True,
    archived: bool = True,
    write_to_file: bool = True,
    doc_path: Path | None = None,
    backend: str = "opencode",
    provider: str | None = None,
) -> str:
    """
    Deep-research everything remotely related to the inference output.

    Takes the main-subject extraction from infer(), researches every related
    aspect (technical specs, materials, manufacturing, standards, suppliers,
    alternatives, safety, cost, etc.), and writes the findings to
    research_doc.txt.

    Args:
        inference_output: The main-subject noun phrase from infer().
        model: Optional model to use for research.
        auto_approve: Auto-approve tool permissions so web search doesn't hang.
        archived: Keep automated runs out of the active session list.
        write_to_file: If True, write results to research_doc.txt.
        doc_path: Optional custom path for the research document.
        backend: Optional. "opencode" or "g4f". Defaults to "opencode".
        provider: Optional g4f provider name (e.g. "ChatGpt"). Defaults to "ChatGpt".

    Returns:
        The full research document text.
    """
    full_prompt = research_prompt + "\n\nUSER:\n" + inference_output
    result = run_opencode(
        full_prompt,
        model=model,
        auto_approve=auto_approve,
        archived=archived,
        backend=backend,
        provider=provider,
    )

    if write_to_file:
        write_research_doc(result, doc_path)

    return result


def research_from_infer(
    user_prompt: str,
    model: str | None = None,
    auto_approve: bool = True,
    archived: bool = True,
    backend: str = "opencode",
    provider: str | None = None,
) -> str:
    """
    Convenience: run infer() on a user prompt, then deep-research the result.

    Chains inference -> research in one call. Returns the research document.
    """
    from inference_agent import infer

    inference_output = infer(
        user_prompt,
        model=model,
        auto_approve=auto_approve,
        archived=archived,
        backend=backend,
        provider=provider,
    )
    return research(
        inference_output,
        model=model,
        auto_approve=auto_approve,
        archived=archived,
        backend=backend,
        provider=provider,
    )
