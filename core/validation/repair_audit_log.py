"""Append-only, hash-chained SQLite audit log for repair workflow events.

This detects accidental or unsophisticated edits to recorded event history; it is
not tamper-proof against an administrator who can rewrite the database and hashes.
Only workflow metadata and payload digests are stored, not full engineering inputs.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator
import uuid


_GENESIS_HASH = "0" * 64


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


class RepairAuditLog:
    """Persist audit events to SQLite and verify their hash chain."""

    def __init__(self, database_path: str | Path):
        self._uri = str(database_path) == ":memory:"
        self._keeper = None
        if self._uri:
            self.database_path = f"file:repair_audit_{uuid.uuid4().hex}?mode=memory&cache=shared"
            self._keeper = sqlite3.connect(self.database_path, uri=True, timeout=10)
        else:
            self.database_path = str(database_path)
            Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS repair_audit_events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT NOT NULL UNIQUE,
                    workflow_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    metadata_json TEXT NOT NULL,
                    payload_sha256 TEXT,
                    previous_event_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL UNIQUE
                )
                """
            )
            connection.execute(
                """
                CREATE TRIGGER IF NOT EXISTS repair_audit_no_update
                BEFORE UPDATE ON repair_audit_events
                BEGIN SELECT RAISE(ABORT, 'repair audit log is append-only'); END
                """
            )
            connection.execute(
                """
                CREATE TRIGGER IF NOT EXISTS repair_audit_no_delete
                BEFORE DELETE ON repair_audit_events
                BEGIN SELECT RAISE(ABORT, 'repair audit log is append-only'); END
                """
            )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=10, uri=self._uri)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    @staticmethod
    def _event_hash(event: dict[str, Any]) -> str:
        return hashlib.sha256(_canonical_json(event).encode("utf-8")).hexdigest()

    def append_event(
        self,
        *,
        workflow_id: str,
        event_type: str,
        actor: str,
        metadata: dict[str, Any] | None = None,
        payload: Any = None,
        created_at_utc: str | None = None,
    ) -> dict[str, Any]:
        """Append an event; payload is represented only by its SHA-256 digest."""
        for name, value in (("workflow_id", workflow_id), ("event_type", event_type), ("actor", actor)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if metadata is not None and not isinstance(metadata, dict):
            raise ValueError("metadata must be a dictionary")
        timestamp = created_at_utc or datetime.now(timezone.utc).isoformat()
        payload_digest = None if payload is None else hashlib.sha256(
            _canonical_json(payload).encode("utf-8")
        ).hexdigest()
        event_id = hashlib.sha256(
            f"{workflow_id}|{event_type}|{timestamp}|{actor}|{payload_digest}".encode("utf-8")
        ).hexdigest()
        metadata_json = _canonical_json(metadata or {})

        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            last = connection.execute(
                "SELECT event_hash FROM repair_audit_events ORDER BY sequence DESC LIMIT 1"
            ).fetchone()
            previous_hash = last["event_hash"] if last else _GENESIS_HASH
            event = {
                "event_id": event_id,
                "workflow_id": workflow_id,
                "event_type": event_type,
                "created_at_utc": timestamp,
                "actor": actor.strip(),
                "metadata_json": metadata_json,
                "payload_sha256": payload_digest,
                "previous_event_hash": previous_hash,
            }
            event_hash = self._event_hash(event)
            connection.execute(
                """
                INSERT INTO repair_audit_events (
                    event_id, workflow_id, event_type, created_at_utc, actor,
                    metadata_json, payload_sha256, previous_event_hash, event_hash
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event_id, workflow_id, event_type, timestamp, actor.strip(),
                    metadata_json, payload_digest, previous_hash, event_hash,
                ),
            )
        return {**event, "metadata": json.loads(metadata_json), "event_hash": event_hash}

    def list_events(self, workflow_id: str | None = None) -> list[dict[str, Any]]:
        """Return stored events in append order, optionally filtered by workflow."""
        with self._connection() as connection:
            if workflow_id is None:
                rows = connection.execute(
                    "SELECT * FROM repair_audit_events ORDER BY sequence"
                ).fetchall()
            else:
                rows = connection.execute(
                    "SELECT * FROM repair_audit_events WHERE workflow_id = ? ORDER BY sequence",
                    (workflow_id,),
                ).fetchall()
        events = []
        for row in rows:
            event = dict(row)
            event["metadata"] = json.loads(event.pop("metadata_json"))
            events.append(event)
        return events

    def verify_chain(self) -> dict[str, Any]:
        """Check every event hash and predecessor link across the full database."""
        events = self.list_events()
        previous_hash = _GENESIS_HASH
        for index, event in enumerate(events, start=1):
            core = {
                "event_id": event["event_id"],
                "workflow_id": event["workflow_id"],
                "event_type": event["event_type"],
                "created_at_utc": event["created_at_utc"],
                "actor": event["actor"],
                "metadata_json": _canonical_json(event["metadata"]),
                "payload_sha256": event["payload_sha256"],
                "previous_event_hash": event["previous_event_hash"],
            }
            if event["previous_event_hash"] != previous_hash:
                return {"valid": False, "checked_events": index, "failed_sequence": event["sequence"], "reason": "previous_hash_mismatch"}
            if self._event_hash(core) != event["event_hash"]:
                return {"valid": False, "checked_events": index, "failed_sequence": event["sequence"], "reason": "event_hash_mismatch"}
            previous_hash = event["event_hash"]
        return {"valid": True, "checked_events": len(events), "failed_sequence": None, "reason": None}
