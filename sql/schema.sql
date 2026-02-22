-- LLM Observer telemetry schema (standalone)
-- Run this in a dedicated observability Supabase project.

-- Events table: one row per LLM API call
CREATE TABLE IF NOT EXISTS llm_telemetry (
    id BIGSERIAL PRIMARY KEY,
    event_id TEXT NOT NULL,
    run_id TEXT NOT NULL,
    span_id TEXT DEFAULT '',
    parent_span_id TEXT DEFAULT '',
    pipeline_id TEXT NOT NULL DEFAULT 'unknown',
    pipeline_version TEXT DEFAULT 'dev',

    -- Call metadata
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    operation TEXT DEFAULT '',
    iteration INTEGER DEFAULT 0,

    -- Timing
    started_at TIMESTAMPTZ,
    ended_at TIMESTAMPTZ,
    latency_ms DOUBLE PRECISION DEFAULT 0,

    -- Tokens & cost
    input_tokens INTEGER DEFAULT 0,
    output_tokens INTEGER DEFAULT 0,
    estimated_cost_usd DOUBLE PRECISION DEFAULT 0,

    -- Result
    success BOOLEAN DEFAULT TRUE,
    output_type TEXT DEFAULT 'text',
    error_category TEXT DEFAULT 'none',
    error_message TEXT DEFAULT '',

    -- Retries
    attempt INTEGER DEFAULT 1,
    max_retries INTEGER DEFAULT 0,

    -- Input / Output content traces
    input_preview TEXT DEFAULT '',
    output_preview TEXT DEFAULT '',

    -- Output analysis
    output_hash TEXT DEFAULT '',
    structure_hash TEXT DEFAULT '',
    output_stats JSONB DEFAULT '{}',

    -- Extensibility
    prompt_version TEXT DEFAULT '',
    quality_score DOUBLE PRECISION,
    metadata JSONB DEFAULT '{}',

    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_llm_telemetry_pipeline_run ON llm_telemetry (pipeline_id, run_id);
CREATE INDEX IF NOT EXISTS idx_llm_telemetry_provider_op ON llm_telemetry (provider, operation);
CREATE INDEX IF NOT EXISTS idx_llm_telemetry_created ON llm_telemetry (created_at);

-- Run summaries table: one row per pipeline run
CREATE TABLE IF NOT EXISTS llm_run_summaries (
    id BIGSERIAL PRIMARY KEY,
    run_id TEXT UNIQUE NOT NULL,
    pipeline_id TEXT NOT NULL DEFAULT 'unknown',
    pipeline_version TEXT DEFAULT 'dev',
    mode TEXT DEFAULT '',

    started_at TIMESTAMPTZ,
    ended_at TIMESTAMPTZ,
    total_latency_ms DOUBLE PRECISION DEFAULT 0,

    total_calls INTEGER DEFAULT 0,
    total_input_tokens INTEGER DEFAULT 0,
    total_output_tokens INTEGER DEFAULT 0,
    total_cost_usd DOUBLE PRECISION DEFAULT 0,
    total_errors INTEGER DEFAULT 0,
    error_rate DOUBLE PRECISION DEFAULT 0,
    total_tool_iterations INTEGER DEFAULT 0,

    by_provider JSONB DEFAULT '[]',

    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_llm_run_summaries_pipeline_mode ON llm_run_summaries (pipeline_id, mode);
CREATE INDEX IF NOT EXISTS idx_llm_run_summaries_created ON llm_run_summaries (created_at);
