import json
import os
import sqlite3
import threading
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Store:
    def __init__(self, path: str | None = None):
        self.path = path or os.getenv("AGN_DB_PATH", "data/agn-sandbox.db")
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self._migrate()

    def connect(self):
        connection = sqlite3.connect(self.path, check_same_thread=False)
        connection.row_factory = sqlite3.Row
        return connection

    def _migrate(self):
        with self.lock, self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS journeys (
                    id TEXT PRIMARY KEY,
                    traveller_name TEXT NOT NULL,
                    origin TEXT NOT NULL,
                    destination TEXT NOT NULL,
                    consent_reference TEXT NOT NULL,
                    status TEXT NOT NULL,
                    events_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS utp_messages (
                    id TEXT PRIMARY KEY,
                    envelope_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    received_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS consents (
                    id TEXT PRIMARY KEY,
                    subject TEXT NOT NULL,
                    scope TEXT NOT NULL,
                    status TEXT NOT NULL,
                    evidence TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    revoked_at TEXT
                );
                CREATE TABLE IF NOT EXISTS audit_events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    action TEXT NOT NULL,
                    resource_type TEXT NOT NULL,
                    resource_id TEXT NOT NULL,
                    evidence TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    hash TEXT NOT NULL
                );
                """
            )

    def add_audit(self, action: str, resource_type: str, resource_id: str, evidence: str, actor: str):
        with self.lock, self.connect() as connection:
            previous = connection.execute(
                "SELECT hash FROM audit_events ORDER BY sequence DESC LIMIT 1"
            ).fetchone()
            previous_hash = previous["hash"] if previous else "0" * 64
            timestamp = utc_now()
            payload = f"{action}|{resource_type}|{resource_id}|{evidence}|{actor}|{timestamp}|{previous_hash}"
            digest = sha256(payload.encode()).hexdigest()
            connection.execute(
                """INSERT INTO audit_events
                   (action, resource_type, resource_id, evidence, actor, timestamp, previous_hash, hash)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (action, resource_type, resource_id, evidence, actor, timestamp, previous_hash, digest),
            )

    def verify_audit_chain(self) -> bool:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM audit_events ORDER BY sequence ASC"
            ).fetchall()
        previous = "0" * 64
        for row in rows:
            payload = (
                f"{row['action']}|{row['resource_type']}|{row['resource_id']}|"
                f"{row['evidence']}|{row['actor']}|{row['timestamp']}|{row['previous_hash']}"
            )
            if row["previous_hash"] != previous:
                return False
            if sha256(payload.encode()).hexdigest() != row["hash"]:
                return False
            previous = row["hash"]
        return True
