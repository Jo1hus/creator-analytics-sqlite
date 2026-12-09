"""Store and report time-stamped creator analytics with SQLite."""
import argparse
import csv
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import re
import sqlite3
import sys

SCHEMA = Path(__file__).with_name("schema.sql")
COLUMNS = ("platform", "account", "external_id", "title", "observed_at", "views")
REPORT_COLUMNS = (*COLUMNS, "views_since_previous")
MAX_VIEWS = 2**63 - 1


def initialize(connection):
    connection.executescript(SCHEMA.read_text(encoding="utf-8"))


def normalize_time(value):
    date = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if date.tzinfo is None:
        raise ValueError("observed_at needs a timezone, such as Z or +06:00")
    return date.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def import_snapshots(connection, source):
    reader = csv.DictReader(source, strict=True)
    fields = reader.fieldnames or []
    if len(fields) != len(set(fields)) or any(name not in fields for name in COLUMNS):
        raise ValueError("CSV must include unique headers for " + ", ".join(COLUMNS))
    count = 0
    with connection:
        for row in reader:
            if None in row or any(row[name] is None or not row[name].strip() for name in COLUMNS):
                raise ValueError(f"line {reader.line_num}: expected a value in every required column")
            platform, account, external_id, title, observed, views = (row[name].strip() for name in COLUMNS)
            try:
                timestamp = normalize_time(observed)
                if not re.fullmatch(r"[0-9]{1,19}", views) or int(views) > MAX_VIEWS:
                    raise ValueError("views must be a nonnegative SQLite integer")
            except (ValueError, OverflowError) as error:
                raise ValueError(f"line {reader.line_num}: {error}") from error
            key = (platform.casefold(), account, external_id)
            connection.execute(
                """
                INSERT INTO posts (platform, account, external_id, title) VALUES (?, ?, ?, ?)
                ON CONFLICT (platform, account, external_id) DO NOTHING
                """,
                (*key, title),
            )
            connection.execute(
                """
                INSERT INTO snapshots (post_id, observed_at, views)
                SELECT id, ?, ? FROM posts WHERE platform = ? AND account = ? AND external_id = ?
                ON CONFLICT (post_id, observed_at) DO UPDATE SET views = excluded.views
                """,
                (timestamp, int(views), *key),
            )
            count += 1
        if not count:
            raise ValueError("CSV has no snapshots")
    return count


def report(connection, output, platform=None):
    query = "SELECT " + ", ".join(REPORT_COLUMNS) + " FROM latest_post_metrics"
    params = ()
    if platform:
        query += " WHERE platform = ?"
        params = (platform.casefold(),)
    rows = connection.execute(query + " ORDER BY platform, views DESC, account, external_id", params)
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(REPORT_COLUMNS)
    writer.writerows(
        tuple("'" + value if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@"))
              else value for value in row)
        for row in rows
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, type=Path, help="SQLite database path")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init", help="create the database schema")
    sub.add_parser("import", help="store snapshots from a UTF-8 CSV").add_argument("csv", type=Path)
    sub.add_parser("report", help="write latest snapshots as CSV").add_argument("--platform")
    args = parser.parse_args(argv)
    try:
        if args.command == "report":
            database = args.db.resolve().as_uri() + "?mode=ro"
            with closing(sqlite3.connect(database, uri=True)) as connection:
                report(connection, sys.stdout, args.platform)
        elif args.command == "init":
            with closing(sqlite3.connect(args.db)) as connection:
                initialize(connection)
        else:
            with args.csv.open(encoding="utf-8-sig", newline="") as source:
                with closing(sqlite3.connect(args.db)) as connection:
                    initialize(connection)
                    print(f"Imported {import_snapshots(connection, source)} snapshots.", file=sys.stderr)
    except (ValueError, OSError, csv.Error, sqlite3.Error) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
