CREATE TABLE IF NOT EXISTS posts (
    id SERIAL PRIMARY KEY,
    company_name TEXT NOT NULL,
    source TEXT NOT NULL,
    post_url TEXT UNIQUE NOT NULL,
    caption TEXT,
    posted_at TIMESTAMP,
    collected_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS summaries (
    id SERIAL PRIMARY KEY,
    post_id INTEGER REFERENCES posts(id) ON DELETE CASCADE,
    category TEXT,
    summary TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);
