from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from base_agent import run_opencode

_PROMPT_PATH = Path(__file__).resolve().parent / "cad_prompt.txt"
_BATCH_PROMPT_PATH = Path(__file__).resolve().parent / "cad_batch_prompt.txt"
CAD_DIR = Path(__file__).resolve().parent / "cad"

try:
    with open(_PROMPT_PATH, "r", encoding="utf-8") as f:
        cad_prompt = f.read()
except FileNotFoundError:
    raise RuntimeError(
        f"CAD prompt file not found: {_PROMPT_PATH}. "
        "Make sure cad_prompt.txt lives next to sub_agents.py."
    )

try:
    with open(_BATCH_PROMPT_PATH, "r", encoding="utf-8") as f:
        cad_batch_prompt = f.read()
except FileNotFoundError:
    raise RuntimeError(
        f"CAD batch prompt file not found: {_BATCH_PROMPT_PATH}. "
        "Make sure cad_batch_prompt.txt lives next to sub_agents.py."
    )


CAD_DIR.mkdir(parents=True, exist_ok=True)


def generate_cad_for_parts(
    parts: list[str],
    research_text: str = "",
    model: str | None = None,
    auto_approve: bool = True,
    archived: bool = True,
    cad_dir: Path | None = None,
    backend: str = "opencode",
    provider: str | None = None,
    batch: bool = True,
    parallel: bool = False,
    max_workers: int = 4,
) -> list[Path]:
    """
    Generate a CadQuery Python script for each part.

    By default (batch=True) all parts are sent to a single opencode run that
    returns every part's code in === PART N === ... === END PART N === blocks.
    This collapses N subprocess invocations into 1, which is the biggest
    speedup available since each opencode run has fixed startup overhead.

    Set parallel=True to generate parts concurrently with a thread pool
    (one opencode run per part, running in parallel). Useful when the batch
    prompt is too large for the model's context window or when you want
    per-part fault isolation.

    Set batch=False and parallel=False for strictly sequential generation
    (slowest, most isolated).

    Args:
        parts: List of part description strings (from parts_agent.split_into_parts).
        research_text: Optional full research document for context.
        model: Optional model to use for code generation.
        auto_approve: Auto-approve tool permissions so calls don't hang.
        archived: Keep automated runs out of the active session list.
        cad_dir: Optional custom directory for CAD output (default: ./cad).
        backend: Optional. "opencode" or "g4f". Defaults to "opencode".
        provider: Optional g4f provider name. Defaults to "ChatGpt".
        batch: If True (default), generate all parts in one opencode call.
        parallel: If True and batch=False, generate parts concurrently via
                  ThreadPoolExecutor with max_workers threads.
        max_workers: Number of threads for parallel per-part generation.

    Returns:
        A list of Path objects pointing to each generated CAD file.
    """
    target_dir = cad_dir if cad_dir is not None else CAD_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    if batch and len(parts) > 1:
        try:
            return _generate_cad_batch(
                parts,
                research_text,
                target_dir,
                model=model,
                auto_approve=auto_approve,
                archived=archived,
                backend=backend,
                provider=provider,
            )
        except Exception as exc:
            # Batch failed (e.g. opencode rate-limited). Fall back to
            # generating each part individually so the pipeline still
            # completes, one part at a time.
            print(
                f"[warn] batch CAD generation failed ({exc}); "
                "falling back to per-part generation"
            )

    if parallel:
        return _generate_cad_parallel(
            parts,
            research_text,
            target_dir,
            model=model,
            auto_approve=auto_approve,
            archived=archived,
            backend=backend,
            provider=provider,
            max_workers=max_workers,
        )

    created: list[Path] = []
    for index, part in enumerate(parts, start=1):
        safe_name = _safe_filename(part)
        out_path = target_dir / f"part_{index:02d}_{safe_name}.py"
        # Idempotent cache: skip regeneration if file already exists.
        if out_path.exists() and out_path.stat().st_size > 0:
            created.append(out_path)
            continue

        full_prompt = _build_cad_prompt(part, research_text)
        code = run_opencode(
            full_prompt,
            model=model,
            auto_approve=auto_approve,
            archived=archived,
            backend=backend,
            provider=provider,
        )

        code = _strip_code_fences(code)
        if not code:
            continue
        out_path.write_text(code, encoding="utf-8")
        created.append(out_path)

    return created


def _generate_cad_parallel(
    parts: list[str],
    research_text: str,
    target_dir: Path,
    model: str | None = None,
    auto_approve: bool = True,
    archived: bool = True,
    backend: str = "opencode",
    provider: str | None = None,
    max_workers: int = 4,
) -> list[Path]:
    """Generate CAD for all parts concurrently using a thread pool.

    Each part gets its own opencode run, but they run in parallel so the
    wall-clock time is roughly that of the slowest part rather than the sum.
    Results are returned in part order.

    If opencode is rate-limited, :func:`run_opencode` transparently falls
    back to g4f so the pipeline still produces CAD files.
    """
    created: list[Path] = [None] * len(parts)

    def _gen_one(index: int, part: str) -> tuple[int, Path | None]:
        safe_name = _safe_filename(part)
        out_path = target_dir / f"part_{index:02d}_{safe_name}.py"
        # Idempotent cache.
        if out_path.exists() and out_path.stat().st_size > 0:
            return index, out_path

        full_prompt = _build_cad_prompt(part, research_text)
        try:
            code = run_opencode(
                full_prompt,
                model=model,
                auto_approve=auto_approve,
                archived=archived,
                backend=backend,
                provider=provider,
            )
        except Exception as exc:
            print(f"[warn] part {index} failed ({exc}); skipping")
            return index, None

        code = _strip_code_fences(code)
        if not code:
            return index, None
        out_path.write_text(code, encoding="utf-8")
        return index, out_path

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {
            pool.submit(_gen_one, i, part): i for i, part in enumerate(parts, start=1)
        }
        for future in as_completed(futures):
            index, out_path = future.result()
            if out_path is not None:
                created[index - 1] = out_path

    # Filter out None entries (failed parts), preserve order.
    return [p for p in created if p is not None]


def _generate_cad_batch(
    parts: list[str],
    research_text: str,
    target_dir: Path,
    model: str | None = None,
    auto_approve: bool = True,
    archived: bool = True,
    backend: str = "opencode",
    provider: str | None = None,
) -> list[Path]:
    """Send all parts to a single opencode run and split the output into files."""
    full_prompt = _build_cad_batch_prompt(parts, research_text)
    result = run_opencode(
        full_prompt,
        model=model,
        auto_approve=auto_approve,
        archived=archived,
        backend=backend,
        provider=provider,
    )

    blocks = _parse_batch_cad_output(result, len(parts))
    created: list[Path] = []
    for index, (part, code) in enumerate(zip(parts, blocks), start=1):
        safe_name = _safe_filename(part)
        out_path = target_dir / f"part_{index:02d}_{safe_name}.py"
        # Idempotent cache: skip regeneration if file already exists.
        if out_path.exists() and out_path.stat().st_size > 0:
            created.append(out_path)
            continue
        if not code:
            continue
        out_path.write_text(code, encoding="utf-8")
        created.append(out_path)

    return created


def _build_cad_prompt(part: str, research_text: str) -> str:
    """Build the full prompt sent to the CAD code-generation sub-agent."""
    sections = [cad_prompt, ""]
    sections.append("PART DESCRIPTION:")
    sections.append(part)
    sections.append("")
    if research_text.strip():
        sections.append("RESEARCH DOCUMENT (for context):")
        sections.append(research_text)
        sections.append("")
    sections.append("Generate the CadQuery Python code for this part now:")
    return "\n".join(sections)


def _build_cad_batch_prompt(parts: list[str], research_text: str) -> str:
    """Build the batch prompt that generates all parts in one opencode call."""
    sections = [cad_batch_prompt, ""]
    sections.append("PARTS LIST:")
    for index, part in enumerate(parts, start=1):
        sections.append(f"PART {index}: {part}")
    sections.append("")
    if research_text.strip():
        sections.append("RESEARCH DOCUMENT (for context):")
        sections.append(research_text)
        sections.append("")
    sections.append("Generate CadQuery Python code for every part above, one block per part:")
    return "\n".join(sections)


def _parse_batch_cad_output(text: str, expected_count: int) -> list[str]:
    """Parse === PART N === ... === END PART N === blocks from batch output."""
    import re

    text = text.strip()

    # Find all PART blocks
    pattern = re.compile(
        r"=== PART\s+(\d+)\s*:\s*(.*?)===\s*\n(.*?)\n===\s*END\s+PART\s+\1\s*===",
        re.DOTALL,
    )
    blocks_by_index: dict[int, str] = {}
    for match in pattern.finditer(text):
        idx = int(match.group(1))
        code = match.group(3).strip()
        blocks_by_index[idx] = code

    # Fallback: if markers missing, split on fenced code blocks
    if not blocks_by_index:
        fence_pattern = re.compile(r"```python\s*\n(.*?)\n```", re.DOTALL)
        blocks = fence_pattern.findall(text)
        for i, code in enumerate(blocks, start=1):
            blocks_by_index[i] = code.strip()

    # Assemble in order, filling missing with empty
    result: list[str] = []
    for i in range(1, expected_count + 1):
        result.append(blocks_by_index.get(i, ""))

    return result


def _safe_filename(part: str) -> str:
    """Turn a part description into a filesystem-safe filename stem."""
    import re

    stem = part.lower()
    stem = re.sub(r"[^a-z0-9]+", "_", stem)
    stem = stem.strip("_")
    if not stem:
        stem = "part"
    return stem[:60]


def _strip_code_fences(code: str) -> str:
    """Remove accidental Markdown wrappers from model output.

    Handles:
    - ```python ... ``` and ``` ... ``` code fences
    - g4f-style leading headers like "#### "
    - Leading/trailing whitespace
    """
    import re

    code = code.strip()

    # Drop code fences
    if code.startswith("```"):
        lines = code.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        code = "\n".join(lines)

    # Strip g4f-style leading markdown headers (e.g. "#### ", "### ", "# ")
    lines = code.splitlines()
    cleaned = []
    for line in lines:
        stripped = line.lstrip()
        if stripped.startswith("#") and not stripped.startswith("#!"):
            # Skip pure header lines
            if re.match(r"^#+\s*$", stripped):
                continue
            # Strip leading hashes but keep content (e.g. "#### code" -> "code")
            line = re.sub(r"^#+\s*", "", line)
        cleaned.append(line)
    code = "\n".join(cleaned)

    return code.strip()


def generate_cad_for_infer(
    user_prompt: str,
    model: str | None = None,
    auto_approve: bool = True,
    archived: bool = True,
    backend: str = "g4f",
    provider: str | None = None,
    cad_backend: str = "opencode",
    cad_provider: str | None = None,
    batch: bool = True,
    parallel: bool = False,
    max_workers: int = 4,
) -> dict:
    """
    Convenience: run the full pipeline end-to-end.

    1. infer() the main subject from the user prompt (g4f/gpt by default)
    2. research() everything about it (g4f/gpt by default)
    3. split_into_parts() the research into a parts list (g4f/gpt by default)
    4. generate_cad_for_parts() to write CadQuery code for each part (opencode by default)

    Note: research() must finish before split_into_parts() because part
    splitting needs the research text. CAD generation is the parallelizable
    stage — use batch=True (one call for all parts) or parallel=True
    (concurrent per-part calls via thread pool).

    Returns a dict with:
        inference: str
        research: str
        parts: list[str]
        cad_files: list[Path]
    """
    from inference_agent import infer
    from research_agent import research
    from parts_agent import split_into_parts

    inference_output = infer(
        user_prompt,
        model=model,
        auto_approve=auto_approve,
        archived=archived,
        backend=backend,
        provider=provider,
    )
    research_output = research(
        inference_output,
        model=model,
        auto_approve=auto_approve,
        archived=archived,
        backend=backend,
        provider=provider,
    )
    parts = split_into_parts(
        research_output,
        model=model,
        auto_approve=auto_approve,
        archived=archived,
        backend=backend,
        provider=provider,
    )
    cad_files = generate_cad_for_parts(
        parts,
        research_text=research_output,
        model=model,
        auto_approve=auto_approve,
        archived=archived,
        backend=cad_backend,
        provider=cad_provider,
        batch=batch,
        parallel=parallel,
        max_workers=max_workers,
    )

    return {
        "inference": inference_output,
        "research": research_output,
        "parts": parts,
        "cad_files": cad_files,
    }
