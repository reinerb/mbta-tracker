SCHEMA_QUERY = """CREATE TABLE IF NOT EXISTS raw_snapshots (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source TEXT NOT NULL,
    fetched_at timestamptz NOT NULL,
    payload jsonb NOT NULL,
    UNIQUE (source, fetched_at)
);"""
