from __future__ import annotations

import json
import sqlite3
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Protocol
from uuid import UUID

import httpx


class StoreError(RuntimeError):
    pass


TABLE_COLUMNS: dict[str, frozenset[str]] = {
    "users": frozenset(
        {
            "id",
            "email",
            "display_name",
            "preferred_language",
            "accessibility_preferences",
            "created_at",
            "updated_at",
        }
    ),
    "matters": frozenset(
        {
            "id",
            "user_id",
            "title",
            "category",
            "jurisdiction_state",
            "jurisdiction_district",
            "status",
            "issue_summary",
            "created_at",
            "updated_at",
        }
    ),
    "conversations": frozenset({"id", "matter_id", "user_id", "language", "created_at"}),
    "messages": frozenset(
        {"id", "conversation_id", "role", "content", "source_metadata", "created_at"}
    ),
    "documents": frozenset(
        {
            "id",
            "user_id",
            "matter_id",
            "storage_path",
            "filename",
            "mime_type",
            "checksum",
            "status",
            "uploaded_at",
        }
    ),
    "document_extractions": frozenset(
        {"id", "document_id", "page_number", "extracted_text", "confidence", "extraction_version"}
    ),
    "evidence_items": frozenset(
        {
            "id",
            "user_id",
            "matter_id",
            "document_id",
            "event_date",
            "description",
            "verification_status",
            "created_at",
        }
    ),
    "timeline_events": frozenset(
        {
            "id",
            "user_id",
            "matter_id",
            "event_date",
            "title",
            "description",
            "source_document_id",
            "created_at",
        }
    ),
    "generated_drafts": frozenset(
        {
            "id",
            "user_id",
            "matter_id",
            "template_type",
            "language",
            "content",
            "fields",
            "template_version",
            "jurisdiction",
            "completeness_report",
            "content_version",
            "review_status",
            "created_at",
            "updated_at",
        }
    ),
    "draft_revisions": frozenset(
        {
            "id",
            "draft_id",
            "user_id",
            "content_version",
            "fields",
            "content",
            "completeness_report",
            "created_at",
        }
    ),
    "tasks": frozenset(
        {
            "id",
            "user_id",
            "matter_id",
            "title",
            "due_date",
            "due_date_source",
            "status",
            "notes",
            "reference_number",
            "created_at",
            "updated_at",
        }
    ),
    "matter_notes": frozenset(
        {"id", "user_id", "matter_id", "content", "created_at", "updated_at"}
    ),
    "reminders": frozenset(
        {"id", "task_id", "user_id", "notification_channel", "scheduled_at", "created_at"}
    ),
    "legal_sources": frozenset(
        {
            "id",
            "title",
            "authority",
            "url",
            "jurisdiction",
            "document_type",
            "publication_date",
            "effective_date",
            "last_verified_at",
            "version",
            "ingested_at",
            "status",
        }
    ),
    "legal_chunks": frozenset(
        {
            "id",
            "source_id",
            "text",
            "page_or_section",
            "embedding",
            "version",
            "chunk_index",
            "content_hash",
        }
    ),
    "directory_entries": frozenset(
        {
            "id",
            "institution_type",
            "name",
            "jurisdiction_state",
            "jurisdiction_district",
            "address",
            "phone",
            "official_url",
            "verified_at",
            "source_url",
        }
    ),
    "consents": frozenset({"id", "user_id", "purpose", "scope", "granted_at", "revoked_at"}),
    "audit_events": frozenset(
        {"id", "user_id", "action", "resource_type", "resource_id", "timestamp"}
    ),
}

_SQLITE_SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    email TEXT,
    display_name TEXT,
    preferred_language TEXT NOT NULL DEFAULT 'en',
    accessibility_preferences TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT
);
CREATE TABLE IF NOT EXISTS matters (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    jurisdiction_state TEXT,
    jurisdiction_district TEXT,
    status TEXT NOT NULL DEFAULT 'open',
    issue_summary TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    matter_id TEXT REFERENCES matters(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    language TEXT NOT NULL DEFAULT 'en',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    source_metadata TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    matter_id TEXT REFERENCES matters(id) ON DELETE CASCADE,
    storage_path TEXT NOT NULL UNIQUE,
    filename TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    checksum TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'uploaded',
    uploaded_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS document_extractions (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    page_number INTEGER NOT NULL,
    extracted_text TEXT NOT NULL,
    confidence REAL,
    extraction_version TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS evidence_items (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    matter_id TEXT NOT NULL REFERENCES matters(id) ON DELETE CASCADE,
    document_id TEXT REFERENCES documents(id) ON DELETE SET NULL,
    event_date TEXT,
    description TEXT NOT NULL,
    verification_status TEXT NOT NULL DEFAULT 'user_provided_unverified',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS timeline_events (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    matter_id TEXT NOT NULL REFERENCES matters(id) ON DELETE CASCADE,
    event_date TEXT,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    source_document_id TEXT REFERENCES documents(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS generated_drafts (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    matter_id TEXT REFERENCES matters(id) ON DELETE CASCADE,
    template_type TEXT NOT NULL,
    language TEXT NOT NULL DEFAULT 'en',
    content TEXT,
    fields TEXT NOT NULL DEFAULT '{}',
    template_version TEXT NOT NULL DEFAULT '1.0.0',
    jurisdiction TEXT NOT NULL DEFAULT 'India; confirm applicable jurisdiction.',
    completeness_report TEXT NOT NULL DEFAULT '{}',
    content_version INTEGER NOT NULL DEFAULT 1,
    review_status TEXT NOT NULL DEFAULT 'draft_review_required',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS draft_revisions (
    id TEXT PRIMARY KEY,
    draft_id TEXT NOT NULL REFERENCES generated_drafts(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    content_version INTEGER NOT NULL,
    fields TEXT NOT NULL DEFAULT '{}',
    content TEXT NOT NULL,
    completeness_report TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    UNIQUE(draft_id, content_version)
);
CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    matter_id TEXT NOT NULL REFERENCES matters(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    due_date TEXT,
    due_date_source TEXT,
    status TEXT NOT NULL DEFAULT 'not_started',
    notes TEXT,
    reference_number TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS matter_notes (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    matter_id TEXT NOT NULL REFERENCES matters(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reminders (
    id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    notification_channel TEXT NOT NULL,
    scheduled_at TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS legal_sources (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    authority TEXT NOT NULL,
    url TEXT NOT NULL,
    jurisdiction TEXT,
    document_type TEXT,
    publication_date TEXT,
    effective_date TEXT,
    last_verified_at TEXT,
    version TEXT,
    ingested_at TEXT,
    status TEXT NOT NULL DEFAULT 'unverified'
);
CREATE TABLE IF NOT EXISTS legal_chunks (
    id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES legal_sources(id) ON DELETE CASCADE,
    text TEXT NOT NULL,
    page_or_section TEXT,
    embedding TEXT,
    version TEXT NOT NULL,
    chunk_index INTEGER NOT NULL DEFAULT 0,
    content_hash TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS directory_entries (
    id TEXT PRIMARY KEY,
    institution_type TEXT NOT NULL,
    name TEXT NOT NULL,
    jurisdiction_state TEXT,
    jurisdiction_district TEXT,
    address TEXT,
    phone TEXT,
    official_url TEXT,
    verified_at TEXT,
    source_url TEXT
);
CREATE TABLE IF NOT EXISTS consents (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    purpose TEXT NOT NULL,
    scope TEXT NOT NULL,
    granted_at TEXT NOT NULL,
    revoked_at TEXT
);
CREATE TABLE IF NOT EXISTS audit_events (
    id TEXT PRIMARY KEY,
    user_id TEXT REFERENCES users(id) ON DELETE SET NULL,
    action TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    resource_id TEXT,
    timestamp TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS matters_user_updated_idx ON matters(user_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS conversations_user_created_idx
    ON conversations(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS documents_user_uploaded_idx ON documents(user_id, uploaded_at DESC);
CREATE INDEX IF NOT EXISTS document_extractions_page_idx
    ON document_extractions(document_id, page_number);
CREATE INDEX IF NOT EXISTS draft_revisions_draft_version_idx
    ON draft_revisions(draft_id, content_version DESC);
CREATE INDEX IF NOT EXISTS tasks_user_status_idx ON tasks(user_id, status);
CREATE INDEX IF NOT EXISTS matter_notes_matter_created_idx
    ON matter_notes(matter_id, created_at DESC);
CREATE INDEX IF NOT EXISTS timeline_matter_date_idx ON timeline_events(matter_id, event_date);
CREATE INDEX IF NOT EXISTS audit_user_timestamp_idx ON audit_events(user_id, timestamp DESC);
"""


class DataStore(Protocol):
    def initialize(self) -> None: ...

    def close(self) -> None: ...

    def ensure_user(self, user_id: UUID) -> None: ...

    def list_rows(
        self,
        table: str,
        filters: Mapping[str, str],
        *,
        limit: int = 100,
        order_by: str | None = None,
    ) -> list[dict[str, Any]]: ...

    def get_row(self, table: str, filters: Mapping[str, str]) -> dict[str, Any] | None: ...

    def insert_row(self, table: str, values: Mapping[str, Any]) -> dict[str, Any]: ...

    def update_rows(
        self, table: str, filters: Mapping[str, str], values: Mapping[str, Any]
    ) -> bool: ...

    def delete_rows(self, table: str, filters: Mapping[str, str]) -> bool: ...


class SQLiteStore:
    def __init__(self, path: Path) -> None:
        self._path = path

    def initialize(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self._path) as connection:
            connection.executescript(_SQLITE_SCHEMA)
            self._ensure_column(connection, "users", "email", "TEXT")
            self._ensure_column(connection, "users", "display_name", "TEXT")
            self._ensure_column(connection, "users", "updated_at", "TEXT")
            self._ensure_column(
                connection, "generated_drafts", "fields", "TEXT NOT NULL DEFAULT '{}'"
            )
            self._ensure_column(
                connection,
                "generated_drafts",
                "template_version",
                "TEXT NOT NULL DEFAULT '1.0.0'",
            )
            self._ensure_column(
                connection,
                "generated_drafts",
                "jurisdiction",
                "TEXT NOT NULL DEFAULT 'India; confirm applicable jurisdiction.'",
            )
            self._ensure_column(
                connection,
                "generated_drafts",
                "completeness_report",
                "TEXT NOT NULL DEFAULT '{}'",
            )
            self._ensure_column(connection, "legal_sources", "ingested_at", "TEXT")
            self._ensure_column(
                connection,
                "legal_chunks",
                "chunk_index",
                "INTEGER NOT NULL DEFAULT 0",
            )
            self._ensure_column(
                connection,
                "legal_chunks",
                "content_hash",
                "TEXT NOT NULL DEFAULT ''",
            )
            self._ensure_column(connection, "tasks", "notes", "TEXT")
            self._ensure_column(connection, "tasks", "reference_number", "TEXT")
            connection.execute(
                "CREATE INDEX IF NOT EXISTS legal_chunks_source_version_idx "
                "ON legal_chunks(source_id, version, chunk_index)"
            )

    @staticmethod
    def _ensure_column(
        connection: sqlite3.Connection,
        table: str,
        column: str,
        definition: str,
    ) -> None:
        existing = {
            str(row[1]) for row in connection.execute(f'PRAGMA table_info("{table}")').fetchall()
        }
        if column not in existing:
            connection.execute(f'ALTER TABLE "{table}" ADD COLUMN "{column}" {definition}')

    def close(self) -> None:
        return

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @staticmethod
    def _validate_table(table: str) -> frozenset[str]:
        if table not in TABLE_COLUMNS:
            raise StoreError("Unknown table")
        return TABLE_COLUMNS[table]

    @staticmethod
    def _where_clause(filters: Mapping[str, str], columns: frozenset[str]) -> tuple[str, list[str]]:
        if not filters:
            return "", []
        if any(column not in columns for column in filters):
            raise StoreError("Unknown filter field")
        clause = " WHERE " + " AND ".join(f'"{column}" = ?' for column in filters)
        return clause, list(filters.values())

    def ensure_user(self, user_id: UUID) -> None:
        with self._connect() as connection:
            connection.execute(
                "INSERT OR IGNORE INTO users (id, created_at) VALUES (?, datetime('now'))",
                (str(user_id),),
            )

    def list_rows(
        self,
        table: str,
        filters: Mapping[str, str],
        *,
        limit: int = 100,
        order_by: str | None = None,
    ) -> list[dict[str, Any]]:
        columns = self._validate_table(table)
        where, values = self._where_clause(filters, columns)
        order = ""
        if order_by is not None:
            descending = order_by.startswith("-")
            column = order_by[1:] if descending else order_by
            if column not in columns:
                raise StoreError("Unknown sort field")
            order = f' ORDER BY "{column}" {"DESC" if descending else "ASC"}'
        with self._connect() as connection:
            rows = connection.execute(
                f'SELECT * FROM "{table}"{where}{order} LIMIT ?',
                (*values, min(max(limit, 1), 1000)),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_row(self, table: str, filters: Mapping[str, str]) -> dict[str, Any] | None:
        rows = self.list_rows(table, filters, limit=1)
        return rows[0] if rows else None

    def insert_row(self, table: str, values: Mapping[str, Any]) -> dict[str, Any]:
        columns = self._validate_table(table)
        if not values or any(column not in columns for column in values):
            raise StoreError("Unknown or empty insert fields")
        names = list(values)
        placeholders = ", ".join("?" for _ in names)
        quoted_names = ", ".join(f'"{name}"' for name in names)
        parameters = [
            json.dumps(values[name], separators=(",", ":"))
            if isinstance(values[name], (dict, list))
            else values[name]
            for name in names
        ]
        with self._connect() as connection:
            connection.execute(
                f'INSERT INTO "{table}" ({quoted_names}) VALUES ({placeholders})',
                parameters,
            )
        filters = {"id": str(values["id"])} if "id" in values else {}
        inserted = self.get_row(table, filters) if filters else None
        if inserted is None:
            raise StoreError("Inserted row could not be read")
        return inserted

    def delete_rows(self, table: str, filters: Mapping[str, str]) -> bool:
        columns = self._validate_table(table)
        if not filters:
            raise StoreError("Delete requires an ownership filter")
        where, values = self._where_clause(filters, columns)
        with self._connect() as connection:
            cursor = connection.execute(f'DELETE FROM "{table}"{where}', values)
            return cursor.rowcount > 0

    def update_rows(
        self, table: str, filters: Mapping[str, str], values: Mapping[str, Any]
    ) -> bool:
        columns = self._validate_table(table)
        if not filters or not values:
            raise StoreError("Update requires ownership filters and values")
        if any(column not in columns for column in values):
            raise StoreError("Unknown update field")
        where, filter_values = self._where_clause(filters, columns)
        assignments = ", ".join(f'"{column}" = ?' for column in values)
        update_values = [
            json.dumps(value, separators=(",", ":")) if isinstance(value, (dict, list)) else value
            for value in values.values()
        ]
        with self._connect() as connection:
            cursor = connection.execute(
                f'UPDATE "{table}" SET {assignments}{where}',
                (*update_values, *filter_values),
            )
            return cursor.rowcount > 0


class SupabaseRestStore:
    def __init__(self, supabase_url: str, service_role_key: str) -> None:
        self._client = httpx.Client(
            base_url=f"{supabase_url.rstrip('/')}/rest/v1/",
            headers={
                "apikey": service_role_key,
                "Authorization": f"Bearer {service_role_key}",
                "Content-Type": "application/json",
            },
            timeout=15,
        )

    def initialize(self) -> None:
        return

    def close(self) -> None:
        self._client.close()

    def _request(
        self,
        method: str,
        table: str,
        *,
        params: Mapping[str, str] | None = None,
        json_body: Mapping[str, Any] | None = None,
        prefer: str | None = None,
    ) -> list[dict[str, Any]]:
        if table not in TABLE_COLUMNS:
            raise StoreError("Unknown table")
        headers = {"Prefer": prefer} if prefer else {}
        try:
            response = self._client.request(
                method,
                table,
                params=params,
                json=json_body,
                headers=headers,
            )
            response.raise_for_status()
            if not response.content:
                return []
            payload = response.json()
        except (httpx.HTTPError, ValueError) as error:
            raise StoreError("Database request failed") from error
        if not isinstance(payload, list):
            raise StoreError("Database returned an invalid response")
        return [row for row in payload if isinstance(row, dict)]

    def ensure_user(self, user_id: UUID) -> None:
        self._request(
            "POST",
            "users",
            params={"on_conflict": "id"},
            json_body={"id": str(user_id)},
            prefer="resolution=merge-duplicates,return=minimal",
        )

    def list_rows(
        self,
        table: str,
        filters: Mapping[str, str],
        *,
        limit: int = 100,
        order_by: str | None = None,
    ) -> list[dict[str, Any]]:
        columns = SQLiteStore._validate_table(table)
        if any(column not in columns for column in filters):
            raise StoreError("Unknown filter field")
        params = {"select": "*", "limit": str(min(max(limit, 1), 1000))}
        params.update({column: f"eq.{value}" for column, value in filters.items()})
        if order_by is not None:
            descending = order_by.startswith("-")
            column = order_by[1:] if descending else order_by
            if column not in columns:
                raise StoreError("Unknown sort field")
            direction = "desc" if descending else "asc"
            params["order"] = f"{column}.{direction}"
        return self._request("GET", table, params=params)

    def get_row(self, table: str, filters: Mapping[str, str]) -> dict[str, Any] | None:
        rows = self.list_rows(table, filters, limit=1)
        return rows[0] if rows else None

    def insert_row(self, table: str, values: Mapping[str, Any]) -> dict[str, Any]:
        columns = SQLiteStore._validate_table(table)
        if not values or any(column not in columns for column in values):
            raise StoreError("Unknown or empty insert fields")
        rows = self._request(
            "POST",
            table,
            params={"select": "*"},
            json_body=values,
            prefer="return=representation",
        )
        if not rows:
            raise StoreError("Database did not return the inserted row")
        return rows[0]

    def delete_rows(self, table: str, filters: Mapping[str, str]) -> bool:
        columns = SQLiteStore._validate_table(table)
        if not filters or any(column not in columns for column in filters):
            raise StoreError("Delete requires a valid ownership filter")
        params = {column: f"eq.{value}" for column, value in filters.items()}
        rows = self._request(
            "DELETE",
            table,
            params=params,
            prefer="return=representation",
        )
        return bool(rows)

    def update_rows(
        self, table: str, filters: Mapping[str, str], values: Mapping[str, Any]
    ) -> bool:
        columns = SQLiteStore._validate_table(table)
        if (
            not filters
            or not values
            or any(column not in columns for column in filters)
            or any(column not in columns for column in values)
        ):
            raise StoreError("Update requires valid ownership filters and values")
        params = {column: f"eq.{value}" for column, value in filters.items()}
        rows = self._request(
            "PATCH",
            table,
            params=params,
            json_body=values,
            prefer="return=representation",
        )
        return bool(rows)
