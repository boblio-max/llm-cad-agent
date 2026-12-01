from pathlib import Path

from base_agent import run_opencode

_PROMPT_PATH = Path(__file__).resolve().parent / "split_parts_prompt.txt"

try:
    with open(_PROMPT_PATH, "r", encoding="utf-8") as f:
        split_parts_prompt = f.read()
except FileNotFoundError:
    raise RuntimeError(
        f"split parts prompt file not found: {_PROMPT_PATH}. "
        "Make sure split_parts_prompt.txt lives next to parts_agent.py."
    )


def split_into_parts(
    research_text: str,
    model: str | None = None,
    auto_approve: bool = True,
    archived: bool = True,
    backend: str = "opencode",
    provider: str | None = None,
) -> list[str]:
    """
    Split a research document into a list of simple, modelable CAD parts.

    Args:
        research_text: The full research document text (from research_agent).
        model: Optional model to use for splitting.
        auto_approve: Auto-approve tool permissions so the call doesn't hang.
        archived: Keep automated runs out of the active session list.
        backend: Optional. "opencode" or "g4f". Defaults to "opencode".
        provider: Optional g4f provider name (e.g. "ChatGpt"). Defaults to "ChatGpt".

    Returns:
        A list of part description strings, e.g.
        ["Housing - 100mm OD cycloidal drive housing, 3D printable PLA",
         "Input shaft - 6mm diameter shaft for 6V DC motor", ...]
    """
    full_prompt = split_parts_prompt + "\n\nRESEARCH DOCUMENT:\n" + research_text
    result = run_opencode(
        full_prompt,
        model=model,
        auto_approve=auto_approve,
        archived=archived,
        backend=backend,
        provider=provider,
    )

    parts = _parse_parts_list(result)
    return parts


def _parse_parts_list(text: str) -> list[str]:
    """Parse the numbered PART list output into a list of part descriptions."""
    parts: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        # Accept "PART 1: description" or "1. description" or "- description"
        if stripped.upper().startswith("PART "):
            # Everything after the first colon
            colon_idx = stripped.find(":")
            if colon_idx != -1:
                desc = stripped[colon_idx + 1:].strip()
            else:
                desc = stripped[len("PART "):].strip()
            # Strip leading part number like "1:" if present
            if desc and desc[0].isdigit():
                colon_idx2 = desc.find(":")
                if colon_idx2 != -1:
                    desc = desc[colon_idx2 + 1:].strip()
            if desc:
                parts.append(desc)
        elif stripped[0].isdigit() and "." in stripped[:4]:
            # "1. description" or "1) description"
            dot_idx = stripped.find(".")
            desc = stripped[dot_idx + 1:].strip()
            if desc:
                parts.append(desc)
        elif stripped.startswith("- ") or stripped.startswith("* "):
            desc = stripped[2:].strip()
            if desc:
                parts.append(desc)

    # Fallback: if nothing parsed, treat each non-empty line as a part
    if not parts:
        for line in text.splitlines():
            stripped = line.strip()
            if stripped:
                parts.append(stripped)

    return parts
