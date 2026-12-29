-- ==================================================
-- E-commerce Data Platform
-- Initial warehouse configuration
-- ==================================================

-- Data architecture layers

CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS intermediate;
CREATE SCHEMA IF NOT EXISTS marts;
CREATE SCHEMA IF NOT EXISTS metadata;


-- ==================================================
-- Pipeline execution tracking
-- ==================================================

CREATE TABLE IF NOT EXISTS metadata.pipeline_runs (
    run_id UUID PRIMARY KEY,
    pipeline_name TEXT NOT NULL,
    source_name TEXT NOT NULL,

    status TEXT NOT NULL DEFAULT 'running'
        CHECK (
            status IN ('running', 'success', 'failed')
        ),

    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ,

    records_extracted BIGINT NOT NULL DEFAULT 0,
    records_loaded BIGINT NOT NULL DEFAULT 0,
    records_rejected BIGINT NOT NULL DEFAULT 0,

    error_message TEXT
);


-- ==================================================
-- Incremental ingestion checkpoints
-- ==================================================

CREATE TABLE IF NOT EXISTS metadata.ingestion_watermarks (
    source_name TEXT PRIMARY KEY,
    last_successful_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- ==================================================
-- Rejected source records
-- ==================================================

CREATE TABLE IF NOT EXISTS metadata.rejected_records (
    rejection_id BIGSERIAL PRIMARY KEY,

    run_id UUID REFERENCES metadata.pipeline_runs(run_id),

    source_name TEXT NOT NULL,
    source_id TEXT,

    payload JSONB NOT NULL,
    rejection_reason TEXT NOT NULL,

    rejected_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- ==================================================
-- Indexes
-- ==================================================

CREATE INDEX IF NOT EXISTS idx_pipeline_runs_name
    ON metadata.pipeline_runs(pipeline_name);

CREATE INDEX IF NOT EXISTS idx_pipeline_runs_started
    ON metadata.pipeline_runs(started_at);

CREATE INDEX IF NOT EXISTS idx_rejected_records_source
    ON metadata.rejected_records(source_name);