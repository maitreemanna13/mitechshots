-- Metadata repository for an ingestion framework. Calder Mutual is fictional.
PRAGMA foreign_keys = ON;

CREATE TABLE source_system (
    system_id      INTEGER PRIMARY KEY,
    name           TEXT NOT NULL UNIQUE,
    kind           TEXT NOT NULL CHECK (kind IN ('file', 'database', 'api', 'topic')),
    owner          TEXT NOT NULL,
    credential_ref TEXT CHECK (credential_ref IS NULL OR (credential_ref LIKE 'vault:%' AND credential_ref NOT LIKE '%password%'))
);

CREATE TABLE dataset (
    dataset_id       INTEGER PRIMARY KEY,
    system_id        INTEGER NOT NULL REFERENCES source_system (system_id),
    name             TEXT NOT NULL,
    target_table     TEXT NOT NULL UNIQUE,
    load_type        TEXT NOT NULL CHECK (load_type IN ('full', 'incremental')),
    watermark_column TEXT,
    key_columns      TEXT NOT NULL,
    active           INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    version          INTEGER NOT NULL DEFAULT 1,
    UNIQUE (system_id, name),
    CHECK (load_type = 'full' OR watermark_column IS NOT NULL)
);

CREATE TABLE column_meta (
    dataset_id  INTEGER NOT NULL REFERENCES dataset (dataset_id),
    name        TEXT NOT NULL,
    data_type   TEXT NOT NULL CHECK (data_type IN ('text', 'integer', 'decimal', 'date', 'timestamp')),
    nullable    INTEGER NOT NULL CHECK (nullable IN (0, 1)),
    is_personal INTEGER NOT NULL DEFAULT 0 CHECK (is_personal IN (0, 1)),
    PRIMARY KEY (dataset_id, name)
);

CREATE TABLE dependency (
    dataset_id INTEGER NOT NULL REFERENCES dataset (dataset_id),
    depends_on INTEGER NOT NULL REFERENCES dataset (dataset_id),
    PRIMARY KEY (dataset_id, depends_on),
    CHECK (dataset_id <> depends_on)
);

-- Every change to a dataset keeps the old version, so that any run can be explained later.
CREATE TABLE dataset_history (
    dataset_id INTEGER, version INTEGER, load_type TEXT, watermark_column TEXT, key_columns TEXT, active INTEGER,
    replaced_at TEXT, PRIMARY KEY (dataset_id, version)
);

CREATE TRIGGER keep_history BEFORE UPDATE ON dataset
BEGIN
    INSERT INTO dataset_history VALUES (OLD.dataset_id, OLD.version, OLD.load_type, OLD.watermark_column, OLD.key_columns, OLD.active, '2026-12-15');
END;

CREATE TABLE run_log (
    run_id INTEGER PRIMARY KEY, dataset_id INTEGER REFERENCES dataset (dataset_id), config_version INTEGER,
    status TEXT CHECK (status IN ('running', 'succeeded', 'failed')), row_count INTEGER
);
