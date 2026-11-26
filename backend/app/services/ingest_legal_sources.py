from __future__ import annotations

import argparse
import sys
from pathlib import Path

from pydantic import ValidationError

from app.core.config import Settings
from app.core.database import DataStore, SQLiteStore, SupabaseRestStore
from app.services.knowledge import KnowledgeService, LegalSourceManifest


def _load_manifest(path: Path) -> LegalSourceManifest:
    try:
        raw = path.read_text(encoding="utf-8")
        return LegalSourceManifest.model_validate_json(raw)
    except (OSError, ValidationError, ValueError) as error:
        raise ValueError(f"Could not validate legal-source manifest: {error}") from error


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Ingest one human-reviewed official legal source manifest."
    )
    parser.add_argument("manifest", type=Path, help="Path to a UTF-8 JSON source manifest")
    arguments = parser.parse_args()

    settings = Settings.from_env()
    if settings.demo_mode:
        store: DataStore = SQLiteStore(settings.data_directory / "demo.sqlite3")
    else:
        if settings.supabase_url is None or settings.supabase_service_role_key is None:
            parser.error("Supabase database configuration is incomplete")
        store = SupabaseRestStore(settings.supabase_url, settings.supabase_service_role_key)

    try:
        manifest = _load_manifest(arguments.manifest)
        store.initialize()
        source_id, chunk_count = KnowledgeService(store).ingest(manifest)
        print(f"Ingested source {source_id} as {chunk_count} chunk(s).")
        return 0
    except (OSError, ValueError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        return 1
    finally:
        store.close()


if __name__ == "__main__":
    raise SystemExit(main())
