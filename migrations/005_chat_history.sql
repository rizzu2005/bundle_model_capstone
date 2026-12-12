CREATE TABLE IF NOT EXISTS chat_sessions (
    session_hash text PRIMARY KEY,
    revision bigint NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS chat_turns (
    session_hash text NOT NULL REFERENCES chat_sessions(session_hash),
    sequence bigint NOT NULL,
    request_id uuid NOT NULL,
    question text NOT NULL,
    reply text NOT NULL,
    presentation jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (session_hash, sequence),
    UNIQUE (session_hash, request_id)
);
