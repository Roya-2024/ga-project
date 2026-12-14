# Campaign analytics | Python ETL and SQL

Three runnable portfolio studies share a local pipeline. All site names, identifiers, transactions and results are synthetic. The scenarios illustrate analytical methods using an October–November 2025 calendar.

## Reproduce

From the repository root, use Python 3.10+ with SQLite 3.25+.

```bash
python projects/campaign-analytics/run.py
```

No packages or credentials are required. The script generates two temporary CSV extracts, validates headers and dates, drops duplicate records, and loads events and vouchers into SQLite. Conflicting primary keys stop the load. Monetary values stay in integer cents through aggregation. A reconciliation check compares total theoretical and actual win before and after rolling events up to member, day and site. Each query writes a CSV in results/.

## 1. [Wednesday traffic](wednesday/analysis.sql)

**Question:** Does a typical Wednesday attract more players than a typical day during the rest of November?

A recursive date spine preserves zero-activity days. Distinct daily players are counted across sites before averaging. Four Wednesdays average 44.50 players versus 38.15 across 26 other days. This comparison describes the sample and cannot isolate a promotion effect.

## 2. [Location loyalty](location/analysis.sql)

**Question:** Which customers visit a site multiple times in a week, and how do they rank by monthly theoretical win?

One visit means one active day per member and site. Weeks start Monday. Partial weeks count only November dates. The maximum weekly count and repeat flag are calculated before ranking members within a site using DENSE_RANK. The report also includes monthly actual win and theoretical win per visit. The sample produces 555 member-site pairs.

## 3. [Halloween redemption and return visits](halloween/analysis.sql)

**Question:** How often do Halloween voucher recipients return in the week after the redemption window?

The demo issues vouchers on October 31 and closes redemption on November 1. A left join keeps recipients with no activity from November 2 through 8. Of 150 recipients, 81 redeemed and 69 did not. Their seven-day return rates are 64.20% and 62.32%, respectively. Redemption is self-selected, so the gap is descriptive.
