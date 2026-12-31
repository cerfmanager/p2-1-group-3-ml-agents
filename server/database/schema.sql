CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY,
    config_id TEXT NOT NULL,
    hyperparameter TEXT NOT NULL,
    value REAL NOT NULL,
    repetition INTEGER NOT NULL,
    machine_id TEXT,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'running', 'completed', 'failed')),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    started_at TEXT,
    completed_at TEXT,
    UNIQUE (config_id, repetition)
);

CREATE INDEX IF NOT EXISTS idx_status ON runs(status);
