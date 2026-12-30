-- Online progress of the players. Rules in progress.js, plan in Docs/Progress-Server.md.
-- One row per player. "stamp" changes on every write: a write made from an old reading is refused.
CREATE TABLE IF NOT EXISTS profiles (
    player_id TEXT PRIMARY KEY,
    credits INTEGER NOT NULL DEFAULT 0 CHECK (credits BETWEEN 0 AND 2000000000),
    sold INTEGER NOT NULL DEFAULT 0 CHECK (sold>=0),   -- in this file, before the share of the wharf
    fame INTEGER NOT NULL DEFAULT 0,
    number INTEGER NOT NULL DEFAULT 1,                 -- files burned before this one, plus one
    doc TEXT NOT NULL,                                 -- charges, trust, shelf, belongings, plan and marks
    file_state TEXT NOT NULL DEFAULT 'station' CHECK (file_state IN ('station','carried','ground','held','home')),
    file_holder TEXT,
    file_price INTEGER NOT NULL DEFAULT 0,
    file_until INTEGER NOT NULL DEFAULT 0,             -- then the file goes back to the station
    visit_id TEXT,
    visit_server TEXT,
    visit_seq INTEGER NOT NULL DEFAULT 0,
    visit_saved INTEGER NOT NULL DEFAULT 0,
    stamp TEXT NOT NULL,
    CHECK ((file_state='held')=(file_holder IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS profiles_holder ON profiles (file_holder);

CREATE INDEX IF NOT EXISTS profiles_money ON profiles (credits DESC, player_id, visit_saved) WHERE credits>0;

-- Every change of credits. Never edited: a mistake is corrected with a new line.
CREATE TABLE IF NOT EXISTS movements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    player_id TEXT NOT NULL,
    amount INTEGER NOT NULL,
    kept INTEGER NOT NULL DEFAULT 0,                   -- share that left the game
    balance INTEGER NOT NULL,
    reason TEXT NOT NULL,
    source TEXT NOT NULL,                              -- save of a match server, or the action of the menu
    at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS movements_player ON movements (player_id,id);
CREATE TRIGGER IF NOT EXISTS movements_fixed BEFORE UPDATE ON movements
BEGIN SELECT RAISE(ABORT,'movements are never edited'); END;
CREATE TRIGGER IF NOT EXISTS movements_kept BEFORE DELETE ON movements
BEGIN SELECT RAISE(ABORT,'movements are never deleted'); END;

-- Messages already applied. The same one again changes nothing.
CREATE TABLE IF NOT EXISTS saves (
    id TEXT PRIMARY KEY,
    hash TEXT NOT NULL,
    at INTEGER NOT NULL
);

-- Copy of each profile taken by the burn itself.
CREATE TABLE IF NOT EXISTS burned (
    player_id TEXT NOT NULL,
    number INTEGER NOT NULL,
    profile TEXT NOT NULL,
    at INTEGER NOT NULL,
    PRIMARY KEY (player_id, number)
);

CREATE TABLE IF NOT EXISTS match_servers (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    key_hash TEXT NOT NULL UNIQUE,
    revoked INTEGER NOT NULL DEFAULT 0,
    created_at INTEGER NOT NULL
);

-- Cities that a match server says are open (cities.js). Old rows mean nothing.
CREATE TABLE IF NOT EXISTS open_cities (
    server_id TEXT PRIMARY KEY,
    city TEXT NOT NULL,
    address TEXT NOT NULL,
    players INTEGER NOT NULL,
    room INTEGER NOT NULL,
    version TEXT NOT NULL,
    seen INTEGER NOT NULL
);

-- Always empty. A false condition inserted here undoes the whole batch.
CREATE TABLE IF NOT EXISTS guard (ok INTEGER NOT NULL CHECK (ok=1));

-- A heartbeat replaces the temporary count with the actual match population.
CREATE TABLE IF NOT EXISTS city_holds (
    server_id TEXT NOT NULL,
    player_id TEXT NOT NULL,
    PRIMARY KEY (server_id, player_id)
);
CREATE TRIGGER IF NOT EXISTS count_city_hold AFTER INSERT ON city_holds
BEGIN
    UPDATE open_cities SET players=players+1 WHERE server_id=NEW.server_id;
END;
CREATE TRIGGER IF NOT EXISTS reset_city_holds AFTER UPDATE OF seen ON open_cities
BEGIN
    DELETE FROM city_holds WHERE server_id=NEW.server_id;
END;
