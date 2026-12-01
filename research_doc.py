"""Helpers for reading and writing the research document (research_doc.txt)."""

from pathlib import Path
from datetime import datetime, timezone

RESEARCH_DOC_PATH = Path(__file__).resolve().parent / "research_doc.txt"


def write_research_doc(content: str, path: Path | None = None) -> Path:
    """Write research findings to research_doc.txt with a header timestamp.

    If path is None, writes to the default RESEARCH_DOC_PATH.

    Returns the path written to.
    """
    if path is None:
        path = RESEARCH_DOC_PATH
    header = (
        f"# Research Document\n"
        f"Generated: {datetime.now(timezone.utc).isoformat()}\n"
        f"Source: research_agent (deep research from inference output)\n"
        f"{'=' * 60}\n\n"
    )
    path.write_text(header + content, encoding="utf-8")
    return path


def read_research_doc(path: Path = RESEARCH_DOC_PATH) -> str:
    """Read research_doc.txt. Returns empty string if missing."""
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def append_research_doc(content: str, path: Path = RESEARCH_DOC_PATH) -> Path:
    """Append a new research block to research_doc.txt."""
    timestamp = f"\n\n---\n# Additional Research\nGenerated: {datetime.now(timezone.utc).isoformat()}\n\n"
    with open(path, "a", encoding="utf-8") as f:
        f.write(timestamp + content)
    return path


def research_doc_exists(path: Path = RESEARCH_DOC_PATH) -> bool:
    return path.exists()
