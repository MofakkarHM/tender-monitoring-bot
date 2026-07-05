CREATE TABLE tender_notices (
    id SERIAL PRIMARY KEY,
    bank_id INTEGER NOT NULL REFERENCES banks(id),
    title TEXT NOT NULL,
    source_url TEXT NOT NULL,
    publish_date DATE,
    scraped_at TIMESTAMP NOT NULL DEFAULT NOW(),
    content_hash TEXT NOT NULL UNIQUE,
    file_path TEXT,
    notified BOOLEAN NOT NULL DEFAULT FALSE
);