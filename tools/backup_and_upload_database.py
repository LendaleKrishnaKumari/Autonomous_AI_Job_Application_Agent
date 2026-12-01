
"""
Create a consistent SQLite backup and upload it to private
Supabase Storage for the Render dashboard.
"""

import hashlib
import os
import sqlite3
import tempfile
from pathlib import Path

import requests
from dotenv import load_dotenv

from config import settings

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

BUCKET = "agent-db-backups"
OBJECT_PATH = "snapshots/job_agent_snapshot_20261201.db"

REQUIRED_TABLES = {
    "jobs",
    "applications",
    "contacts",
    "emails",
    "runs",
    "agent_memory",
    "hr_contacts",
    "daily_stats",
    "drip_outreach",
    "application_status_history",
}


def sha256_file(path):
    digest = hashlib.sha256()

    with Path(path).open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def main():
    source_path = Path(settings.DATABASE_PATH)

    supabase_url = os.getenv("SUPABASE_URL", "").rstrip("/")
    secret_key = os.getenv("SUPABASE_SECRET_KEY", "")

    if not source_path.exists():
        raise FileNotFoundError(
            f"Source database not found: {source_path}"
        )

    if not supabase_url or not secret_key:
        raise RuntimeError("Supabase credentials are missing.")

    backup_directory = PROJECT_ROOT / "data"
    backup_directory.mkdir(parents=True, exist_ok=True)

    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".db",
            dir=backup_directory,
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)

        # Create a consistent SQLite backup.
        source = sqlite3.connect(source_path, timeout=30)
        destination = sqlite3.connect(temporary_path)

        try:
            source.backup(destination)
        finally:
            destination.close()
            source.close()

        # Validate the backup.
        connection = sqlite3.connect(temporary_path)

        try:
            integrity = connection.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]

            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master "
                    "WHERE type='table'"
                ).fetchall()
            }

            missing = REQUIRED_TABLES - tables

            if integrity != "ok":
                raise RuntimeError(
                    f"Backup integrity check failed: {integrity}"
                )

            if missing:
                raise RuntimeError(
                    f"Missing required tables: {sorted(missing)}"
                )

            jobs = connection.execute(
                "SELECT COUNT(*) FROM jobs"
            ).fetchone()[0]

            applications = connection.execute(
                "SELECT COUNT(*) FROM applications"
            ).fetchone()[0]

        finally:
            connection.close()

        print("Backup validation: PASSED")
        print("Jobs:", jobs)
        print("Applications:", applications)
        print("Size (MB):", round(
            temporary_path.stat().st_size / 1048576, 2
        ))

        # Upload to the existing private Supabase object.
        endpoint = (
            f"{supabase_url}/storage/v1/object/"
            f"{BUCKET}/{OBJECT_PATH}"
        )

        headers = {
            "apikey": secret_key,
            "Authorization": f"Bearer {secret_key}",
            "Content-Type": "application/octet-stream",
            "x-upsert": "true",
        }

        with temporary_path.open("rb") as file:
            response = requests.post(
                endpoint,
                headers=headers,
                data=file,
                timeout=180,
            )

        response.raise_for_status()

        print("Supabase upload: SUCCESS")
        print("HTTP status:", response.status_code)
        print("Object:", OBJECT_PATH)

        print(
            "Backup SHA256:",
            sha256_file(temporary_path)
        )

        print(
            "\nNext: restart the Render service to load "
            "the updated snapshot."
        )

    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()


if __name__ == "__main__":
    main()
