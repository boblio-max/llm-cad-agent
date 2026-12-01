import shutil
import subprocess
import tempfile
import time
import re
from pathlib import Path


def _opencode_executable() -> str:
    """Resolve the opencode CLI executable.

    On Windows, shutil.which("opencode") often resolves to opencode.cmd (a batch
    wrapper). Passing long quoted arguments through a .cmd via subprocess.run is
    unreliable: cmd.exe re-parses the command line and mangles embedded quotes
    and newlines, which caused the model to refuse extraction requests. Prefer
    the real opencode.exe when discoverable.
    """
    exe = shutil.which("opencode")
    if exe is None:
        raise RuntimeError(
            "opencode CLI not found on PATH. Install it (npm i -g @opencode/cli) "
            "or add the opencode executable to PATH before calling run_opencode()."
        )

    if Path(exe).suffix.lower() in (".cmd", ".bat", ".ps1"):
        exe_dir = Path(exe).resolve().parent
        candidate = exe_dir / "node_modules" / "@opencode" / "cli" / "bin" / "opencode.exe"
        if candidate.is_file():
            return str(candidate)

    return exe


# Windows command-line length limit (cmd.exe ~8191 chars). Pass prompts longer
# than this to `opencode run --file` instead of as a command-line argument.
_PROMPT_LENGTH_LIMIT = 4000

# Keywords that indicate a transient rate-limit / usage-limit error worth retrying.
_RATE_LIMIT_KEYWORDS = (
    "limit reached",
    "usage limit",
    "rate limit",
    "tokens per minute",
    "TPM",
    "too large for model",
    "quota",
    "throttl",
)


def _is_rate_limit_error(stderr: str) -> bool:
    lower = (stderr or "").lower()
    return any(kw.lower() in lower for kw in _RATE_LIMIT_KEYWORDS)


# g4f free providers that have historically returned real completions
# (not login walls or marketing). Tried in rotation until one works.
_G4F_PROVIDERS = ["ChatGpt", "OpenaiChat"]

# Responses that look like provider login walls / marketing / garbage,
# meaning the provider didn't actually answer the prompt.
_G4F_GARBAGE_MARKERS = (
    "log in to create",
    "sign in with",
    "image creation is only available",
    "copilot moved to a new app",
    "install the new copilot app",
    "if you don't sign in by december",
    "unifiedlink.svc.cloud.microsoft",
    "openappstoreonload",
)


def _is_g4f_garbage(text: str) -> bool:
    """Return True if the g4f response looks like a login wall / marketing."""
    lower = text.lower()
    return any(marker in lower for marker in _G4F_GARBAGE_MARKERS)


def run_g4f(
    prompt: str,
    model: str | None = None,
    provider: str | None = None,
    max_retries: int = 3,
    retry_delay: float = 10.0,
) -> str:
    """Run a prompt through g4f (free LLM provider, no opencode rate limits).

    Defaults to the ChatGpt provider so research/planning agents stay on
    ChatGPT-backed free models instead of opencode's rate-limited iceman-free.
    Tries the explicit provider first (if given), then g4f's auto-selected
    default, rejecting responses that look like login walls or marketing.

    Args:
        prompt: The full prompt text.
        model: Optional g4f model name (e.g. "gpt-4", "gpt-4o").
        provider: Optional single g4f provider name (e.g. "ChatGpt"). If None,
                  tries g4f's default provider then rotates known-good ones.
        max_retries: Number of retries per provider.
        retry_delay: Seconds to wait between retries.

    Returns:
        The model's text response.
    """
    import g4f

    model_name = model or "gpt-4"

    # Build ordered list of providers to try: explicit first, then default,
    # then known-good fallbacks.
    providers_to_try: list[str] = []
    if provider:
        providers_to_try.append(provider)
    providers_to_try.append(None)  # g4f auto-select default
    for p in _G4F_PROVIDERS:
        if p not in providers_to_try:
            providers_to_try.append(p)

    last_error = ""
    for prov_name in providers_to_try:
        provider_obj = None
        if prov_name is not None:
            provider_obj = getattr(g4f.Provider, prov_name, None)
            if provider_obj is None:
                last_error = f"g4f provider not found: {prov_name}"
                continue

        messages = [{"role": "user", "content": prompt}]
        for attempt in range(max_retries + 1):
            try:
                kwargs = dict(model=model_name, messages=messages)
                if provider_obj is not None:
                    kwargs["provider"] = provider_obj
                response = g4f.ChatCompletion.create(**kwargs)
                if response:
                    text = str(response).strip()
                    text = _strip_markdown_wrapper(text)
                    if text and not _is_g4f_garbage(text):
                        return text
                    raise RuntimeError("g4f returned garbage/login-wall response")
                raise RuntimeError("g4f returned empty response")
            except Exception as exc:
                last_error = str(exc)
                if attempt < max_retries:
                    time.sleep(retry_delay)
                    continue
                break  # try next provider
        # Small gap between providers to reduce rate-limit collisions
        time.sleep(2.0)

    raise RuntimeError(
        f"g4f failed across all providers ({providers_to_try}). Last error: {last_error}"
    )


def _strip_markdown_wrapper(text: str) -> str:
    """Strip common LLM markdown wrappers from g4f (and other) output."""
    text = text.strip()

    # Drop code fences
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines)

    # Strip leading markdown headers (e.g. "#### ", "### ", "# ")
    lines = text.splitlines()
    cleaned = []
    for line in lines:
        stripped = line.lstrip()
        if re.match(r"^#+\s*$", stripped):
            continue  # skip pure header lines
        line = re.sub(r"^#+\s*", "", line)
        cleaned.append(line)
    text = "\n".join(cleaned)

    return text.strip()


def run_opencode(
    prompt: str,
    model: str | None = None,
    auto_approve: bool = False,
    archived: bool = True,
    max_retries: int = 3,
    retry_delay: float = 10.0,
    backend: str = "opencode",
    provider: str | None = None,
) -> str:
    """Run a prompt through opencode, with optional g4f backend.

    When ``backend="g4f"``, delegates to :func:`run_g4f` (no opencode rate
    limits). Otherwise runs the opencode CLI with retry-on-rate-limit.

    Free-tier models (e.g. iceman-free) and on-demand Groq models enforce
    usage / TPM limits. When a call is rejected for that reason, wait
    ``retry_delay`` seconds and retry, up to ``max_retries`` times.
    """
    if backend == "g4f":
        try:
            return run_g4f(
                prompt,
                model=model,
                provider=provider,
                max_retries=max_retries,
                retry_delay=retry_delay,
            )
        except RuntimeError as g4f_err:
            # g4f free providers are unreliable (login walls, garbage, rate
            # limits). Fall back to opencode so the pipeline still completes.
            print(f"[warn] g4f unavailable ({g4f_err}); falling back to opencode")
            backend = "opencode"

    exe = _opencode_executable()

    def _build_cmd() -> list[str]:
        cmd = [exe, "run"]
        if model:
            cmd.extend(["--model", model])
        if auto_approve:
            cmd.append("--auto")
        if archived:
            cmd.append("--archived")
        return cmd

    last_stderr = ""
    for attempt in range(max_retries + 1):
        try:
            if len(prompt) > _PROMPT_LENGTH_LIMIT:
                with tempfile.NamedTemporaryFile(
                    mode="w", suffix=".txt", delete=False, encoding="utf-8"
                ) as f:
                    f.write(prompt)
                    tmp_path = f.name
                try:
                    cmd = _build_cmd() + [
                        "--file",
                        tmp_path,
                        "Process the attached prompt.",
                    ]
                    result = subprocess.run(
                        cmd,
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        check=True,
                    )
                finally:
                    Path(tmp_path).unlink(missing_ok=True)
            else:
                cmd = _build_cmd() + [prompt]
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    check=True,
                )
            return result.stdout.strip()
        except subprocess.CalledProcessError as exc:
            last_stderr = exc.stderr or ""
            # Retry on rate-limit OR any transient failure (free tiers are
            # unreliable). Back off between attempts.
            if attempt < max_retries:
                time.sleep(retry_delay * (attempt + 1))
                continue
            # Opencode exhausted: fall back to g4f so the pipeline still
            # produces output when the free tier is rate-limited.
            if backend == "opencode":
                print(
                    f"[warn] opencode rate-limited after {max_retries + 1} "
                    "attempts; falling back to g4f"
                )
                return run_g4f(
                    prompt,
                    model=model,
                    provider=None,
                    max_retries=max_retries,
                    retry_delay=retry_delay,
                )
            raise RuntimeError(
                f"opencode failed after {max_retries + 1} attempts: {last_stderr[:500]}"
            )

    # Unreachable, but keeps type checkers happy.
    return ""

