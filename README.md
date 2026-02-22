# llm-observer

Standalone LLM observability library — cost tracking, token accounting, latency measurement, output fingerprinting, and drift detection for any LLM pipeline.

## Install

```bash
pip install git+https://github.com/rajjagirdar-root/llm-observer.git
# With all optional deps (Rich console, Supabase sink, Prometheus):
pip install "git+https://github.com/rajjagirdar-root/llm-observer.git#egg=llm-observer[all]"
```

## Quick Start

```python
from llm_observer import Observer, observe, span, record_anthropic_call

observer = Observer()          # defaults: JSONL + console sinks
observer.start_run(mode="daily")

# Auto-instrument any LLM call with a decorator
@observe(provider="ollama", operation="categorize")
async def categorize(text, model="gemma3:1b"):
    ...

# Or manually record Anthropic SDK responses
async with span("analysis"):
    response = client.messages.create(...)
    record_anthropic_call(response, model="claude-sonnet-4", iteration=1)

summary = observer.finish_run()
print(summary.total_cost_usd)
```

## Sinks

Events are emitted to one or more sinks:

| Sink | Install extra | Description |
|------|--------------|-------------|
| **JSONL** (default) | — | Writes events + summaries to `data/telemetry/*.jsonl` |
| **Console** | `[console]` | Rich-formatted live table in terminal |
| **Supabase** | `[supabase]` | Writes to Supabase tables (see `sql/schema.sql`) |
| **Prometheus** | `[prometheus]` | Exposes `/metrics` endpoint |
| **HTTP** | — | Posts events to any URL |

## Configuration

Configure via `ObserverConfig` or environment variables:

```bash
LLM_OBSERVER_PIPELINE_ID=my-pipeline    # Pipeline identifier
LLM_OBSERVER_JSONL_DIR=data/telemetry   # JSONL output directory
LLM_OBSERVER_CONSOLE=true               # Enable console sink
LLM_OBSERVER_CONSOLE_VERBOSE=false      # Verbose console output
LLM_OBSERVER_SUPABASE_URL=              # Supabase project URL
LLM_OBSERVER_SUPABASE_KEY=              # Supabase service key
LLM_OBSERVER_CAPTURE_CONTENT=true       # Capture input/output previews
LLM_OBSERVER_CONTENT_MAX_LENGTH=2000    # Max preview length
```

## CLI / Dashboard

```bash
# Launch web dashboard (port 8787)
llm-observer dashboard

# List runs in terminal
llm-observer runs

# Show run detail
llm-observer show <run-id>
```

## Supabase Setup

Apply the schema in `sql/schema.sql` to your Supabase project to create the `llm_telemetry` and `llm_run_summaries` tables.

## License

MIT
