"""Print the bank emails no regex could read, masked, ready to paste into a chat or a bug report.

    python -m apps.finance.show_misses                 # the 10 newest misses
    python -m apps.finance.show_misses 1a15da619e9a6840 1a1951450b50b51d
    python -m apps.finance.show_misses --db path\\to\\finance.db

Run it from the hub folder. Digit runs of 8 or more are masked (XXXX1234), the same masking the
local model gets. Names, merchants and amounts are left as they are: read before you share.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

from .parsers import collapse, mask, parse_email


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("ids", nargs="*", help="Gmail ids from the 'regex miss (bank)' log lines")
    ap.add_argument("--db", default=str(Path("data") / "apps" / "finance.db"))
    ap.add_argument("-n", type=int, default=10, help="how many recent misses (without ids)")
    args = ap.parse_args()

    db = Path(args.db).resolve()
    if not db.is_file():
        raise SystemExit(f"No database at {db}. Run this from the hub folder, or pass --db.")
    conn = sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)  # read-only: safe while the hub runs
    conn.row_factory = sqlite3.Row
    if args.ids:
        marks = ",".join("?" * len(args.ids))
        rows = conn.execute(f"SELECT * FROM emails WHERE gmail_id IN ({marks})", args.ids).fetchall()
    else:
        rows = conn.execute(
            "SELECT e.* FROM parse_misses m JOIN emails e ON e.gmail_id = m.gmail_id"
            " WHERE m.kind = 'bank' ORDER BY e.received_at DESC LIMIT ?", (args.n,)).fetchall()
    if not rows:
        print("No such emails in", args.db)
    for r in rows:
        result = parse_email(r["subject"], r["body"])  # the built-in regexes as they are in this code
        print(f"=== {r['gmail_id']}  {r['received_at']}  from {r['sender']}  status={r['status']}")
        print(f"Subject: {r['subject']}")
        print(f"Built-in regexes now: {getattr(result, 'parser', None) or result or 'no match'}")
        print(mask(collapse(r["body"]))[:1500])
        print()


if __name__ == "__main__":
    main()
