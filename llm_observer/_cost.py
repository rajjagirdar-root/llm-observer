"""Cost-per-token lookup table."""

from __future__ import annotations

# Rates in USD per token
# Format: {model_prefix: (input_cost_per_token, output_cost_per_token)}
COST_TABLE: dict[str, tuple[float, float]] = {
    # Anthropic Claude 4.x / Sonnet
    "claude-sonnet-4": (3.0 / 1_000_000, 15.0 / 1_000_000),
    "claude-opus-4": (15.0 / 1_000_000, 75.0 / 1_000_000),
    # Claude 3.5
    "claude-3-5-sonnet": (3.0 / 1_000_000, 15.0 / 1_000_000),
    "claude-3-5-haiku": (0.80 / 1_000_000, 4.0 / 1_000_000),
    # Claude 3
    "claude-3-opus": (15.0 / 1_000_000, 75.0 / 1_000_000),
    "claude-3-sonnet": (3.0 / 1_000_000, 15.0 / 1_000_000),
    "claude-3-haiku": (0.25 / 1_000_000, 1.25 / 1_000_000),
    # Ollama (local) — free
    "ollama": (0.0, 0.0),
}


def estimate_cost(
    model: str,
    input_tokens: int,
    output_tokens: int,
    provider: str = "",
) -> float:
    """Estimate cost for a single LLM call."""
    if provider == "ollama":
        return 0.0

    # Try exact match first, then prefix match
    for prefix, (input_rate, output_rate) in COST_TABLE.items():
        if model.startswith(prefix):
            return (input_tokens * input_rate) + (output_tokens * output_rate)

    # Unknown model — return 0 rather than guess
    return 0.0
