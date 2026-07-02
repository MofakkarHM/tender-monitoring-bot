CREATE TABLE banks (
    id SERIAL PRIMARY KEY,
    serial INTEGER,
    bank_name TEXT NOT NULL,
    homepage_url TEXT,
    type_flag TEXT,
    tender_link_raw TEXT,
    tender_url TEXT,
    status TEXT NOT NULL CHECK (status IN ('in_scope', 'out_of_scope', 'needs_review')),
    is_pilot BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);