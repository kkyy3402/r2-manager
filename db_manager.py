"""Database manager for storing R2 connections."""
import sqlite3
import json
from pathlib import Path
from typing import Optional


class ConnectionDB:
    """SQLite database manager for R2 connections."""
    
    def __init__(self, db_path: str = None):
        if db_path is None:
            app_dir = Path.home() / ".r3-manager"
            app_dir.mkdir(exist_ok=True)
            db_path = str(app_dir / "connections.db")
        
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize the database schema."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS connections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    account_id TEXT NOT NULL,
                    access_key_id TEXT NOT NULL,
                    secret_access_key TEXT NOT NULL,
                    bucket_name TEXT NOT NULL,
                    endpoint_url TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_used TIMESTAMP
                )
            """)
            conn.commit()
    
    def save_connection(self, name: str, account_id: str, access_key_id: str, 
                        secret_access_key: str, bucket_name: str, 
                        endpoint_url: str = None) -> int:
        """Save a new connection or update existing one."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO connections (name, account_id, access_key_id, 
                    secret_access_key, bucket_name, endpoint_url)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(name) DO UPDATE SET
                    account_id = excluded.account_id,
                    access_key_id = excluded.access_key_id,
                    secret_access_key = excluded.secret_access_key,
                    bucket_name = excluded.bucket_name,
                    endpoint_url = excluded.endpoint_url
            """, (name, account_id, access_key_id, secret_access_key, 
                  bucket_name, endpoint_url))
            conn.commit()
            return cursor.lastrowid
    
    def get_all_connections(self) -> list:
        """Get all saved connections."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM connections ORDER BY last_used DESC, name")
            return [dict(row) for row in cursor.fetchall()]
    
    def get_connection(self, name: str) -> Optional[dict]:
        """Get a specific connection by name."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM connections WHERE name = ?", (name,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def delete_connection(self, name: str) -> bool:
        """Delete a connection by name."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM connections WHERE name = ?", (name,))
            conn.commit()
            return cursor.rowcount > 0
    
    def update_last_used(self, name: str):
        """Update the last_used timestamp."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                UPDATE connections SET last_used = CURRENT_TIMESTAMP 
                WHERE name = ?
            """, (name,))
            conn.commit()
