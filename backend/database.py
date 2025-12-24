"""
NetEng KB - Database Schema and Initialization
SQLite with FTS5 for hybrid search
"""
import sqlite3
import aiosqlite
from pathlib import Path
from typing import Optional
import logging

logger = logging.getLogger(__name__)

SCHEMA = """
-- Knowledge entries (indexed from markdown)
CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_path TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    vendor TEXT,
    category TEXT,
    tags TEXT,  -- JSON array
    content TEXT NOT NULL,
    raw_markdown TEXT NOT NULL,
    difficulty TEXT,
    time_to_resolve TEXT,
    created_at DATETIME,
    updated_at DATETIME,
    last_verified DATETIME,
    checksum TEXT,  -- For detecting file changes
    indexed_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Full-text search virtual table
CREATE VIRTUAL TABLE IF NOT EXISTS entries_fts USING fts5(
    title, 
    content, 
    tags,
    vendor,
    category,
    content=entries,
    content_rowid=id,
    tokenize='porter unicode61'
);

-- Triggers to keep FTS in sync
CREATE TRIGGER IF NOT EXISTS entries_ai AFTER INSERT ON entries BEGIN
    INSERT INTO entries_fts(rowid, title, content, tags, vendor, category)
    VALUES (new.id, new.title, new.content, new.tags, new.vendor, new.category);
END;

CREATE TRIGGER IF NOT EXISTS entries_ad AFTER DELETE ON entries BEGIN
    INSERT INTO entries_fts(entries_fts, rowid, title, content, tags, vendor, category)
    VALUES ('delete', old.id, old.title, old.content, old.tags, old.vendor, old.category);
END;

CREATE TRIGGER IF NOT EXISTS entries_au AFTER UPDATE ON entries BEGIN
    INSERT INTO entries_fts(entries_fts, rowid, title, content, tags, vendor, category)
    VALUES ('delete', old.id, old.title, old.content, old.tags, old.vendor, old.category);
    INSERT INTO entries_fts(rowid, title, content, tags, vendor, category)
    VALUES (new.id, new.title, new.content, new.tags, new.vendor, new.category);
END;

-- Flagged questions (unanswered queries)
CREATE TABLE IF NOT EXISTS flagged_questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT NOT NULL,
    asked_count INTEGER DEFAULT 1,
    first_asked_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_asked_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    web_search_result TEXT,  -- JSON
    status TEXT DEFAULT 'pending',  -- pending, approved, rejected
    reviewed_by TEXT,
    reviewed_at DATETIME,
    approved_entry_id INTEGER REFERENCES entries(id)
);

-- Chat sessions
CREATE TABLE IF NOT EXISTS chat_sessions (
    id TEXT PRIMARY KEY,  -- UUID
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Chat messages
CREATE TABLE IF NOT EXISTS chat_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL REFERENCES chat_sessions(id),
    role TEXT NOT NULL,  -- user, assistant
    content TEXT NOT NULL,
    sources TEXT,  -- JSON array of file paths
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_entries_vendor ON entries(vendor);
CREATE INDEX IF NOT EXISTS idx_entries_category ON entries(category);
CREATE INDEX IF NOT EXISTS idx_entries_checksum ON entries(checksum);
CREATE INDEX IF NOT EXISTS idx_flagged_status ON flagged_questions(status);
CREATE INDEX IF NOT EXISTS idx_messages_session ON chat_messages(session_id);
"""


class Database:
    """Async SQLite database wrapper with FTS5 support"""
    
    def __init__(self, db_path: str = "data/neteng-kb.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._connection: Optional[aiosqlite.Connection] = None
    
    async def connect(self) -> aiosqlite.Connection:
        """Get or create database connection"""
        if self._connection is None:
            self._connection = await aiosqlite.connect(str(self.db_path))
            self._connection.row_factory = aiosqlite.Row
            await self._connection.execute("PRAGMA journal_mode=WAL")
            await self._connection.execute("PRAGMA foreign_keys=ON")
        return self._connection
    
    async def close(self):
        """Close database connection"""
        if self._connection:
            await self._connection.close()
            self._connection = None
    
    async def init_schema(self):
        """Initialize database schema"""
        conn = await self.connect()
        await conn.executescript(SCHEMA)
        await conn.commit()
        logger.info(f"Database initialized at {self.db_path}")
    
    async def fuzzy_search(self, query: str, limit: int = 10) -> list[dict]:
        """
        FTS5 fuzzy search with BM25 ranking
        Returns entries matching the query
        """
        conn = await self.connect()
        
        # FTS5 query with BM25 ranking
        sql = """
        SELECT 
            e.id,
            e.file_path,
            e.title,
            e.vendor,
            e.category,
            e.tags,
            snippet(entries_fts, 1, '<mark>', '</mark>', '...', 32) as snippet,
            bm25(entries_fts) as score
        FROM entries_fts
        JOIN entries e ON entries_fts.rowid = e.id
        WHERE entries_fts MATCH ?
        ORDER BY bm25(entries_fts)
        LIMIT ?
        """
        
        # Escape special FTS5 characters and add prefix matching
        escaped_query = query.replace('"', '""')
        fts_query = f'"{escaped_query}"*'
        
        cursor = await conn.execute(sql, (fts_query, limit))
        rows = await cursor.fetchall()
        
        return [dict(row) for row in rows]
    
    async def get_entry_by_path(self, file_path: str) -> Optional[dict]:
        """Get single entry by file path"""
        conn = await self.connect()
        cursor = await conn.execute(
            "SELECT * FROM entries WHERE file_path = ?",
            (file_path,)
        )
        row = await cursor.fetchone()
        return dict(row) if row else None
    
    async def get_entry_content(self, entry_id: int) -> Optional[str]:
        """Get full markdown content of an entry"""
        conn = await self.connect()
        cursor = await conn.execute(
            "SELECT raw_markdown FROM entries WHERE id = ?",
            (entry_id,)
        )
        row = await cursor.fetchone()
        return row["raw_markdown"] if row else None
    
    async def upsert_entry(self, entry: dict) -> int:
        """Insert or update a knowledge entry"""
        conn = await self.connect()
        
        sql = """
        INSERT INTO entries (
            file_path, title, vendor, category, tags, content, raw_markdown,
            difficulty, time_to_resolve, created_at, updated_at, last_verified, checksum
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(file_path) DO UPDATE SET
            title = excluded.title,
            vendor = excluded.vendor,
            category = excluded.category,
            tags = excluded.tags,
            content = excluded.content,
            raw_markdown = excluded.raw_markdown,
            difficulty = excluded.difficulty,
            time_to_resolve = excluded.time_to_resolve,
            updated_at = excluded.updated_at,
            last_verified = excluded.last_verified,
            checksum = excluded.checksum,
            indexed_at = CURRENT_TIMESTAMP
        """
        
        cursor = await conn.execute(sql, (
            entry["file_path"],
            entry["title"],
            entry.get("vendor"),
            entry.get("category"),
            entry.get("tags"),
            entry["content"],
            entry["raw_markdown"],
            entry.get("difficulty"),
            entry.get("time_to_resolve"),
            entry.get("created_at"),
            entry.get("updated_at"),
            entry.get("last_verified"),
            entry.get("checksum"),
        ))
        await conn.commit()
        return cursor.lastrowid
    
    async def flag_question(self, question: str) -> int:
        """Flag an unanswered question for review"""
        conn = await self.connect()
        
        # Check if already flagged
        cursor = await conn.execute(
            "SELECT id, asked_count FROM flagged_questions WHERE question = ?",
            (question,)
        )
        existing = await cursor.fetchone()
        
        if existing:
            # Increment count
            await conn.execute(
                """UPDATE flagged_questions 
                   SET asked_count = asked_count + 1, last_asked_at = CURRENT_TIMESTAMP
                   WHERE id = ?""",
                (existing["id"],)
            )
            await conn.commit()
            return existing["id"]
        else:
            # Insert new
            cursor = await conn.execute(
                "INSERT INTO flagged_questions (question) VALUES (?)",
                (question,)
            )
            await conn.commit()
            return cursor.lastrowid
    
    async def get_flagged_questions(self, status: str = "pending") -> list[dict]:
        """Get flagged questions by status"""
        conn = await self.connect()
        cursor = await conn.execute(
            """SELECT * FROM flagged_questions 
               WHERE status = ? 
               ORDER BY asked_count DESC, last_asked_at DESC""",
            (status,)
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
    
    async def get_flagged_by_id(self, flagged_id: int) -> dict | None:
        """Get single flagged question by ID"""
        conn = await self.connect()
        cursor = await conn.execute(
            "SELECT * FROM flagged_questions WHERE id = ?",
            (flagged_id,)
        )
        row = await cursor.fetchone()
        return dict(row) if row else None
    
    async def update_flagged_web_result(self, flagged_id: int, result: dict):
        """Store web search result for a flagged question"""
        import json
        conn = await self.connect()
        await conn.execute(
            """UPDATE flagged_questions 
               SET web_search_result = ?, status = 'web_searched'
               WHERE id = ?""",
            (json.dumps(result), flagged_id)
        )
        await conn.commit()
    
    async def update_flagged_status(
        self, 
        flagged_id: int, 
        status: str, 
        reviewed_by: str = None,
        notes: str = None
    ):
        """Update status of a flagged question"""
        conn = await self.connect()
        await conn.execute(
            """UPDATE flagged_questions 
               SET status = ?, reviewed_by = ?, reviewed_at = CURRENT_TIMESTAMP
               WHERE id = ?""",
            (status, reviewed_by, flagged_id)
        )
        await conn.commit()
    
    async def get_top_flagged(self, limit: int = 10) -> list[dict]:
        """Get most frequently asked unanswered questions"""
        conn = await self.connect()
        cursor = await conn.execute(
            """SELECT * FROM flagged_questions 
               WHERE status = 'pending'
               ORDER BY asked_count DESC 
               LIMIT ?""",
            (limit,)
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


# Singleton instance
db = Database()
