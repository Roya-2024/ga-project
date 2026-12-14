"""Run three campaign studies against reproducible synthetic CSV extracts."""
import csv
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def generate(folder):
    rng = random.Random(42)
    with (folder / "visits.csv").open("w", newline="") as visits, (folder / "offers.csv").open("w", newline="") as offers:
        events = csv.writer(visits)
        campaigns = csv.writer(offers)
        events.writerow(["event_id", "member", "day", "site", "theo_cents", "actual_cents"])
        campaigns.writerow(["voucher", "member", "issued", "redeemed"])
        event_id = 0
        for member in range(1, 301):
            if member % 2 == 0:
                redeemed = rng.choice(["", "", "2025-10-31", "2025-11-01"])
                campaigns.writerow([member, member, "2025-10-31", redeemed])
            for offset in range(61):
                day = date(2025, 10, 1) + timedelta(days=offset)
                if rng.random() > 0.13:
                    continue
                for _ in range(rng.randint(1, 2)):
                    event_id += 1
                    row = [event_id, member, day, rng.choice(["North", "South"]),
                           rng.randint(10, 8000), rng.randint(-5000, 12000)]
                    events.writerow(row)
                    if event_id % 40 == 0:
                        events.writerow(row)


def load(db, folder):
    db.executescript("""
        CREATE TABLE visits(event_id INTEGER PRIMARY KEY, member INTEGER, day TEXT,
            site TEXT, theo_cents INTEGER CHECK(theo_cents >= 0), actual_cents INTEGER);
        CREATE TABLE offers(voucher INTEGER PRIMARY KEY, member INTEGER, issued TEXT,
            redeemed TEXT CHECK(redeemed IS NULL OR redeemed >= issued));
    """)
    with db:
        for name in ("visits", "offers"):
            with (folder / f"{name}.csv").open(newline="") as source:
                rows = csv.reader(source)
                header = next(rows)
                fields = [column[1] for column in db.execute(f"PRAGMA table_info({name})")]
                if header != fields:
                    raise ValueError(f"Schema drift in {name}")
                seen = set()
                for row in rows:
                    key = tuple(row)
                    if key in seen:
                        continue
                    seen.add(key)
                    date.fromisoformat(row[2])
                    if name == "offers" and row[3]:
                        date.fromisoformat(row[3])
                    values = [value or None for value in row]
                    placeholders = ",".join("?" for _ in fields)
                    db.execute(f"INSERT INTO {name} VALUES ({placeholders})", values)
        db.execute("""
            CREATE VIEW player_days AS
            SELECT member, day, site, SUM(theo_cents) AS theo, SUM(actual_cents) AS actual
            FROM visits GROUP BY member, day, site
        """)
        totals = db.execute("SELECT SUM(theo_cents), SUM(actual_cents) FROM visits").fetchone()
        if totals != db.execute("SELECT SUM(theo), SUM(actual) FROM player_days").fetchone():
            raise ValueError("Monetary reconciliation failed")


def main():
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        generate(folder)
        db = sqlite3.connect(":memory:")
        load(db, folder)
        reports = {}
        for name in ("wednesday", "location", "halloween"):
            query = (ROOT / name / "analysis.sql").read_text()
            cursor = db.execute(query)
            rows = cursor.fetchall()
            if not rows:
                raise ValueError(f"Empty report: {name}")
            reports[name] = ([col[0] for col in cursor.description], rows)
        db.close()
        output = ROOT / "results"
        output.mkdir(exist_ok=True)
        for name, (columns, rows) in reports.items():
            with (output / f"{name}.csv").open("w", newline="") as target:
                writer = csv.writer(target)
                writer.writerow(columns)
                writer.writerows(rows)
            print(f"{name}: {len(rows)} rows")


if __name__ == "__main__":
    main()
