CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE documents(
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    filename    text NOT NULL,
    content_hash text NOT NULL UNIQUE,
    status       text NOT NULL DEFAULT 'queued',
    created_at   timestamptz DEFAULT now()
);

CREATE TABLE chunks (
    id    bigserial PRIMARY KEY,
    document_id uuid REFERENCES documents(id) ON DELETE CASCADE,
    page  int,
    text  text NOT NULL,
    embeddings  vector(384),
);