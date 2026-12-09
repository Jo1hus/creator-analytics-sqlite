PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY,
    platform TEXT NOT NULL CHECK (length(platform) > 0),
    account TEXT NOT NULL CHECK (length(account) > 0),
    external_id TEXT NOT NULL CHECK (length(external_id) > 0),
    title TEXT NOT NULL CHECK (length(title) > 0),
    UNIQUE (platform, account, external_id)
);

CREATE TABLE IF NOT EXISTS snapshots (
    post_id INTEGER NOT NULL REFERENCES posts(id),
    observed_at TEXT NOT NULL,
    views INTEGER NOT NULL CHECK (views >= 0 AND typeof(views) = 'integer'),
    PRIMARY KEY (post_id, observed_at)
) WITHOUT ROWID;

CREATE VIEW IF NOT EXISTS latest_post_metrics AS
WITH history AS (
    SELECT post_id, observed_at, views,
           ROW_NUMBER() OVER (PARTITION BY post_id ORDER BY observed_at DESC) AS newest,
           LEAD(views) OVER (PARTITION BY post_id ORDER BY observed_at DESC) AS previous_views
    FROM snapshots
)
SELECT p.platform, p.account, p.external_id, p.title, h.observed_at, h.views,
       h.views - h.previous_views AS views_since_previous
FROM history AS h
JOIN posts AS p ON p.id = h.post_id
WHERE h.newest = 1;
