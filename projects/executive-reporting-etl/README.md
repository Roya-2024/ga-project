# Executive reporting ETL

A standalone Python demo of a daily reporting workflow. Two in-memory SQLite databases simulate separate promotions and customer activity systems. All records are fictional. The script needs only Python 3.10+.

## Run

From the repository root:

```bash
python projects/executive-reporting-etl/daily_report.py --day 2026-12-01 --output dashboard.html
```

Open dashboard.html locally. Omit --day to use the machine's current date. The fixtures follow the selected day so the example is repeatable on any date.

## What to check

* **Offers** keeps two named vouchers. SQL excludes the blank campaign and a voucher issued at the next day's boundary. Duplicate voucher keys stop publication.
* **Signups** counts two distinct new members. Keeping this query separate from sessions prevents multiple visits from inflating signup counts.
* **Gaming** aggregates sessions by date and site. One North player wagers 700 cents in two sessions and generates 50 cents in net win. Financial inputs use integer cents.

The extract uses bound dates and an exclusive upper bound. The publisher escapes HTML values and builds a temporary file on the destination filesystem before replacing the previous snapshot. The demo treats an empty section as a failure. For a live feed, distinguish a valid zero-activity day from an incomplete upstream load.

## Deployment boundary

A scheduled job can invoke the command and deliver the output after a successful exit. This example runs locally without external services, production connectors or email delivery.
