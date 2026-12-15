CREATE TABLE IF NOT EXISTS users (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT NOT NULL,
    email    TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL,              -- hashed password
    joined   TEXT NOT NULL DEFAULT (date('now','localtime'))
);

CREATE TABLE IF NOT EXISTS tasks (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title    TEXT NOT NULL,
    due      TEXT NOT NULL,
    priority TEXT NOT NULL CHECK (priority IN ('High','Medium','Low')),
    done     INTEGER NOT NULL DEFAULT 0  -- 0 = Pending, 1 = Completed
);
