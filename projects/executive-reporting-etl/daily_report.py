"""Build a daily HTML snapshot from two synthetic SQLite sources."""
import argparse
import sqlite3
from contextlib import closing
from datetime import date, timedelta
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory


def extract(promotions, activity, start, end):
    params = (start.isoformat(), end.isoformat())
    offers = promotions.execute("""
        SELECT voucher, trim(name), issued, redeemed
        FROM offers
        WHERE issued >= ? AND issued < ?
          AND lower(trim(name)) NOT IN ('', 'blank')
        ORDER BY issued, voucher
    """, params).fetchall()
    signups = activity.execute("""
        SELECT joined, count(DISTINCT customer)
        FROM members WHERE joined >= ? AND joined < ?
        GROUP BY joined ORDER BY joined
    """, params).fetchall()
    play = activity.execute("""
        SELECT day, site, count(DISTINCT customer), sum(wager_cents),
               sum(wager_cents - payout_cents)
        FROM sessions WHERE day >= ? AND day < ?
        GROUP BY day, site ORDER BY day, site
    """, params).fetchall()
    if len({row[0] for row in offers}) != len(offers):
        raise ValueError("Duplicate voucher key")
    return {
        "Offers": (["Voucher", "Campaign", "Issued", "Redeemed"], offers),
        "Signups": (["Date", "New members"], signups),
        "Gaming": (["Day", "Site", "Players", "Wager (cents)", "Net (cents)"], play),
    }


def publish(sections, output):
    parts = ['<!doctype html><meta charset="utf-8"><title>Daily activity</title>',
             '<style>body{font:16px system-ui;margin:4%;color:#16334a}'
             'table{border-collapse:collapse}th,td{padding:8px 16px;text-align:left;'
             'border-bottom:1px solid #cad9df}th{background:#e4f4f2}</style>',
             '<h1>Daily activity</h1>']
    for title, (columns, rows) in sections.items():
        if not rows:
            raise ValueError(f"Empty section: {title}")
        parts.append(f"<h2>{escape(title)}</h2><table><tr>")
        parts.extend(f"<th>{escape(name)}</th>" for name in columns)
        parts.append("</tr>")
        for row in rows:
            parts.append("<tr>")
            parts.extend(f"<td>{escape(str(v)) if v is not None else '—'}</td>" for v in row)
            parts.append("</tr>")
        parts.append("</table>")
    with TemporaryDirectory(dir=output.parent) as folder:
        temp = Path(folder) / "snapshot.html"
        temp.write_text("\n".join(parts), encoding="utf-8")
        temp.replace(output)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--day", type=date.fromisoformat, default=date.today())
    parser.add_argument("--output", type=Path, default=Path("dashboard.html"))
    args = parser.parse_args()
    day = args.day.isoformat()
    end = args.day + timedelta(days=1)
    with closing(sqlite3.connect(":memory:")) as promotions, closing(sqlite3.connect(":memory:")) as activity:
        promotions.execute("CREATE TABLE offers(voucher, name, issued, redeemed)")
        promotions.executemany("INSERT INTO offers VALUES (?,?,?,?)", [
            (1, "Welcome", day, day), (2, "Blank", day, None),
            (3, "Weekend", end.isoformat(), None), (4, "Return", day, None),
        ])
        activity.execute("CREATE TABLE members(customer PRIMARY KEY, joined)")
        activity.executemany("INSERT INTO members VALUES (?,?)", [(101, day), (102, day)])
        activity.execute("CREATE TABLE sessions(day, site, customer, wager_cents, payout_cents)")
        activity.executemany("INSERT INTO sessions VALUES (?,?,?,?,?)", [
            (day, "North", 101, 500, 350), (day, "North", 101, 200, 300),
            (day, "South", 102, 800, 600),
        ])
        snapshot = extract(promotions, activity, args.day, end)
        publish(snapshot, args.output)
    print(f"Published {args.output} for {day}")


if __name__ == "__main__":
    main()
