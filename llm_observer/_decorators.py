"""Decorators for automatic LLM call observation."""

from __future__ import annotations

import functools
import logging
from datetime import datetime, timezone
from time import monotonic
from typing import Any, Callable

from ._cost import estimate_cost
from ._observer import get_observer, consume_pending_tokens
from ._output import compute_output_hash, compute_structure_hash, compute_json_stats
from ._types import LLMEvent, OutputType, ErrorCategory

logger = logging.getLogger(__name__)


def _classify_output(result: Any) -> OutputType:
    """Classify the output type of an LLM call result."""
    if result is None:
        return OutputType.EMPTY
    if isinstance(result, dict):
        if result.get("parse_error"):
            return OutputType.ERROR
        return OutputType.JSON
    if isinstance(result, list):
        return OutputType.JSON
    if isinstance(result, str):
        return OutputType.TEXT if result.strip() else OutputType.EMPTY
    return OutputType.TEXT


def _classify_error(exc: Exception) -> ErrorCategory:
    """Classify an exception into an error category."""
    exc_type = type(exc).__name__.lower()
    exc_msg = str(exc).lower()

    if "rate" in exc_msg or "429" in exc_msg or "rate_limit" in exc_type:
        return ErrorCategory.RATE_LIMIT
    if "timeout" in exc_type or "timeout" in exc_msg:
        return ErrorCategory.TIMEOUT
    if "auth" in exc_msg or "401" in exc_msg or "403" in exc_msg or "unauthorized" in exc_msg:
        return ErrorCategory.AUTH
    if "invalid" in exc_msg or "400" in exc_msg or "validation" in exc_msg:
        return ErrorCategory.INVALID_REQUEST
    if "500" in exc_msg or "502" in exc_msg or "503" in exc_msg or "server" in exc_msg:
        return ErrorCategory.SERVER_ERROR
    if "connect" in exc_type or "connection" in exc_msg:
        return ErrorCategory.CONNECTION
    if "json" in exc_type or "parse" in exc_msg or "decode" in exc_msg:
        return ErrorCategory.PARSE
    return ErrorCategory.UNKNOWN


def _truncate(text: str, max_len: int) -> str:
    """Truncate text to max_len, appending ... if truncated."""
    if len(text) <= max_len:
        return text
    return text[:max_len] + "..."


def _build_input_preview(func: Callable, args: tuple, kwargs: dict, max_len: int) -> str:
    """Build a human-readable preview of the function's input arguments."""
    import inspect
    sig = inspect.signature(func)
    bound = sig.bind(*args, **kwargs)
    bound.apply_defaults()

    parts: list[str] = []
    for name, value in bound.arguments.items():
        if name in ("self", "cls"):
            continue
        val_str = str(value)
        # Truncate individual arg values to keep preview manageable
        if len(val_str) > max_len // 2:
            val_str = val_str[:max_len // 2] + "..."
        parts.append(f"{name}={val_str}")
    return _truncate(", ".join(parts), max_len)


def _build_output_preview(result: Any, max_len: int) -> str:
    """Build a human-readable preview of the function's output."""
    if result is None:
        return ""
    if isinstance(result, (dict, list)):
        import json
        try:
            text = json.dumps(result, default=str, ensure_ascii=False)
        except Exception:
            text = str(result)
    else:
        text = str(result)
    return _truncate(text, max_len)


def observe(
    provider: str = "",
    model_param: str = "model",
    operation: str = "",
    prompt_version: str = "",
) -> Callable:
    """
    Decorator for async functions that make LLM calls.

    Usage:
        @observe(provider="ollama", operation="categorize_article")
        async def categorize_article(title, snippet, model="gemma3:1b"):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            observer = get_observer()
            if observer is None:
                return await func(*args, **kwargs)

            # Extract model from kwargs or function signature
            model = kwargs.get(model_param, "")
            if not model:
                import inspect
                sig = inspect.signature(func)
                params = list(sig.parameters.keys())
                if model_param in params:
                    idx = params.index(model_param)
                    if idx < len(args):
                        model = args[idx]
                    elif model_param in sig.parameters and sig.parameters[model_param].default is not inspect.Parameter.empty:
                        model = sig.parameters[model_param].default

            max_len = observer.content_max_length

            event = LLMEvent(
                provider=provider,
                model=str(model),
                operation=operation or func.__name__,
                prompt_version=prompt_version,
                started_at=datetime.now(timezone.utc).isoformat(),
            )

            # Capture input content
            if observer.capture_content:
                try:
                    event.input_preview = _build_input_preview(func, args, kwargs, max_len)
                except Exception:
                    pass

            start = monotonic()
            try:
                result = await func(*args, **kwargs)
                event.success = True
                event.output_type = _classify_output(result)

                # Capture output content
                if observer.capture_content:
                    try:
                        event.output_preview = _build_output_preview(result, max_len)
                    except Exception:
                        pass

                # Compute output fingerprints for JSON outputs
                if isinstance(result, (dict, list)):
                    try:
                        event.output_hash = compute_output_hash(result)
                        event.structure_hash = compute_structure_hash(result)
                        event.output_stats = compute_json_stats(result)
                    except Exception:
                        pass

                return result
            except Exception as exc:
                event.success = False
                event.output_type = OutputType.ERROR
                event.error_category = _classify_error(exc)
                event.error_message = str(exc)[:500]
                if observer.capture_content:
                    event.output_preview = f"ERROR: {str(exc)[:max_len]}"
                raise
            finally:
                event.ended_at = datetime.now(timezone.utc).isoformat()
                event.latency_ms = (monotonic() - start) * 1000

                # Pick up any token counts injected by the decorated function
                pending = consume_pending_tokens()
                if pending:
                    event.input_tokens = pending.get("input_tokens", 0)
                    event.output_tokens = pending.get("output_tokens", 0)

                event.estimated_cost_usd = estimate_cost(
                    model=event.model,
                    input_tokens=event.input_tokens,
                    output_tokens=event.output_tokens,
                    provider=event.provider,
                )
                observer.record(event)

        return wrapper
    return decorator


def _extract_anthropic_response_text(response: Any, max_len: int) -> str:
    """Extract readable text from Anthropic response content blocks."""
    if not hasattr(response, "content"):
        return ""
    parts: list[str] = []
    for block in response.content:
        block_type = getattr(block, "type", "")
        if block_type == "text":
            text_val = getattr(block, "text", "")
            parts.append(str(text_val) if text_val else "")
        elif block_type == "tool_use":
            import json
            name = getattr(block, "name", "?")
            inp = getattr(block, "input", {})
            try:
                inp_str = json.dumps(inp, default=str, ensure_ascii=False)
            except Exception:
                inp_str = str(inp)
            parts.append(f"[tool_use: {name}({_truncate(inp_str, max_len // 4)})]")
    return _truncate("\n".join(parts), max_len)


def record_anthropic_call(
    response: Any,
    model: str = "",
    iteration: int = 0,
    latency_ms: float = 0.0,
    tool_names: list[str] | None = None,
    operation: str = "analyze",
    input_messages: list[dict] | None = None,
    system_prompt: str | None = None,
) -> None:
    """
    Record a single Anthropic API call from a tool-use loop iteration.
    Call this after each self.client.messages.create() in the analyzer.

    Args:
        response: The Anthropic API response object.
        input_messages: The messages list sent to the API (for tracing).
        system_prompt: The system prompt sent (for tracing, first iteration only).
    """
    observer = get_observer()
    if observer is None:
        return

    usage = getattr(response, "usage", None)
    input_tokens = int(getattr(usage, "input_tokens", 0) or 0) if usage else 0
    output_tokens = int(getattr(usage, "output_tokens", 0) or 0) if usage else 0

    # Detect tool use blocks
    has_tool_use = False
    if hasattr(response, "content"):
        for block in response.content:
            if getattr(block, "type", "") == "tool_use":
                has_tool_use = True
                break

    max_len = observer.content_max_length
    input_preview = ""
    output_preview = ""

    if observer.capture_content:
        # Build input preview from messages
        if input_messages:
            import json
            # Show the last user message (most relevant for the current iteration)
            last_user = ""
            for msg in reversed(input_messages):
                if msg.get("role") == "user":
                    content = msg.get("content", "")
                    if isinstance(content, str):
                        last_user = content
                    elif isinstance(content, list):
                        # Tool results or structured content
                        try:
                            last_user = json.dumps(content, default=str, ensure_ascii=False)
                        except Exception:
                            last_user = str(content)
                    break
            prefix = ""
            if system_prompt and iteration <= 1:
                prefix = f"[system] {_truncate(system_prompt, max_len // 3)}\n\n"
            input_preview = _truncate(prefix + last_user, max_len)

        # Build output preview from response
        output_preview = _extract_anthropic_response_text(response, max_len)

    event = LLMEvent(
        provider="anthropic",
        model=model,
        operation=operation,
        iteration=iteration,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        latency_ms=latency_ms,
        started_at=datetime.now(timezone.utc).isoformat(),
        ended_at=datetime.now(timezone.utc).isoformat(),
        output_type=OutputType.TOOL_USE if has_tool_use else OutputType.TEXT,
        estimated_cost_usd=estimate_cost(
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            provider="anthropic",
        ),
        input_preview=input_preview,
        output_preview=output_preview,
        metadata={
            "tool_names": tool_names or [],
        },
    )

    observer.record(event)
