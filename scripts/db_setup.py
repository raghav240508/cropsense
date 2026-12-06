"""CLI utility to initialize and seed the CropSense MySQL 8.0 database."""

from __future__ import annotations

import argparse
import getpass
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from db.database import DatabaseManager

META_PATH = PROJECT_ROOT / "ml" / "model" / "model_metadata.json"
ENV_PATH = PROJECT_ROOT / ".env"


def main() -> None:
    """Create cropsense_db, tables, and seed initial data in MySQL 8.0."""
    parser = argparse.ArgumentParser(description="Initialize CropSense MySQL database.")
    parser.add_argument("--host", default=None, help="MySQL host (default from .env or localhost)")
    parser.add_argument("--port", type=int, default=None, help="MySQL port (default 3306)")
    parser.add_argument("--user", default=None, help="MySQL user (default root)")
    parser.add_argument("--password", default=None, help="MySQL password (prompts if omitted and not in .env)")
    parser.add_argument("--database", default=None, help="Target database name (default cropsense_db)")
    parser.add_argument(
        "--save-env",
        action="store_true",
        help="Write the working connection settings into .env",
    )
    args = parser.parse_args()

    db = DatabaseManager(
        host=args.host,
        port=args.port,
        user=args.user,
        password=args.password,
        database=args.database,
    )

    if args.password is None and not db.password:
        entered = getpass.getpass(f"Enter MySQL password for {db.user}@{db.host}:{db.port}: ")
        db.password = entered

    metadata = json.loads(META_PATH.read_text(encoding="utf-8"))
    counts = db.init_schema_and_seed(metadata["crop_ideal_profiles"])

    if args.save_env or not ENV_PATH.exists():
        ENV_PATH.write_text(
            f"MYSQL_HOST={db.host}\n"
            f"MYSQL_PORT={db.port}\n"
            f"MYSQL_USER={db.user}\n"
            f"MYSQL_PASSWORD={db.password}\n"
            f"MYSQL_DATABASE={db.database}\n",
            encoding="utf-8",
        )
        print(f"Saved connection config to {ENV_PATH}")

    print(f"MySQL database '{db.database}' initialized successfully!")
    print("Table row counts:", json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
