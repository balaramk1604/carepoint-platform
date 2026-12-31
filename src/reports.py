"""Profiling, SQL query runner, lineage, performance comparison."""
import re
import time
import pandas as pd
from .config import OUT, ROOT
from .db import connect, query, execute
from .extract import extract_batch
from .transform import KEYS, DATE_COLS, STATUS_COLS, business_key, parse_dates, std_status

GRAIN = {"department": "one row per department", "doctor": "one row per doctor",
         "patient": "one row per patient per source system", "appointment": "one row per booking",
         "visit": "one row per hospital visit", "lab_order": "one row per test ordered",
         "prescription": "one row per medicine prescribed", "pharmacy_dispensing": "one row per dispensing event",
         "bill": "one row per bill", "payment": "one row per payment attempt", "admission": "one row per inpatient stay"}
REFS = {"appointment": [("patient_id", "patient", "patient_id")], "visit": [("appointment_id", "appointment", "appointment_id")],
        "lab_order": [("visit_id", "visit", "visit_id")], "prescription": [("visit_id", "visit", "visit_id")],
        "pharmacy_dispensing": [("prescription_id", "prescription", "prescription_id")],
        "bill": [("visit_id", "visit", "visit_id")], "payment": [("bill_id", "bill", "bill_id")],
        "admission": [("visit_id", "visit", "visit_id")]}


def profile(batch="batch1"):
    frames = {s: df.drop(columns="source_file") for s, (df, _) in extract_batch(batch).items()}
    summary, details = [], []
    for source, df in frames.items():
        keys = business_key(df, source)
        bad_dates = sum(int(((df[c] != "") & ~df[c].str.match(r"^\d{4}-\d\d-\d\d( \d\d:\d\d:\d\d)?$")).sum())
                        for c in DATE_COLS.get(source, []))
        status = STATUS_COLS.get(source)
        variants = df[status].nunique() if status else 0
        invalid = int(df[status].map(std_status).isna().sum()) if status else 0
        missing_fk = sum(int(((df[c] != "") & ~df[c].isin(frames[p][pc])).sum())
                         for c, p, pc in REFS.get(source, []) if p in frames)
        money = [c for c in df.columns if re.search("charge|amount|discount|quantity", c)]
        suspicious = int(sum((pd.to_numeric(df[c], errors="coerce") < 0).sum() for c in money))
        summary.append({"source": source, "rows": len(df), "columns": df.shape[1],
                        "duplicate_rows": int(df.duplicated().sum()), "distinct_keys": keys.nunique(),
                        "odd_dates": bad_dates, "status_variants": variants, "invalid_status": invalid,
                        "missing_fk": missing_fk, "negative_values": suspicious})
        nulls = (df == "").mean().mul(100).round(2)
        table = "\n".join(f"| {c} | {'datetime' if c in DATE_COLS.get(source, []) else 'numeric' if c in money else 'text'} | {nulls[c]} |"
                          for c in df.columns)
        details.append(f"## {source}\nGrain: {GRAIN[source]}. Business key: {', '.join(KEYS[source])}.\n\n"
                       f"| column | data type | null % |\n|---|---|---|\n{table}\n")
    summary = pd.DataFrame(summary)
    head = "| " + " | ".join(summary.columns) + " |\n|" + "---|" * summary.shape[1] + "\n"
    head += "\n".join("| " + " | ".join(map(str, r)) + " |" for r in summary.values)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "profiling_report.md").write_text("# Source profiling report\n\n" + head + "\n\n" + "\n".join(details), encoding="utf-8")
    print(summary.to_string(index=False))
    print(f"\nFull report: {OUT / 'profiling_report.md'}")


def load_queries():
    text = (ROOT / "sql" / "03_analytics.sql").read_text(encoding="utf-8")
    parts = re.split(r"^-- name: (.+)$", text, flags=re.M)[1:]
    return [(parts[i].strip(), parts[i + 1].strip().rstrip(";")) for i in range(0, len(parts), 2)]


def run_queries(only=None):
    conn = connect()
    folder = OUT / "query_results"
    folder.mkdir(parents=True, exist_ok=True)
    for name, sql in load_queries():
        code = name.split()[0]
        if only and code.lower() != only.lower():
            continue
        df = query(conn, sql)
        df.to_csv(folder / f"{code}.csv", index=False)
        print(f"\n=== {name}  ({len(df)} rows) ===")
        print(df.head(10).to_string(index=False))
    conn.close()


def status():
    conn = connect()
    for title, sql in [
        ("Latest ETL run control", """SELECT run_id, source_name, status, rows_read, inserted, updated, rejected FROM etl_run
            WHERE run_id=(SELECT MAX(run_id) FROM etl_run)"""),
        ("Latest scorecard", "SELECT * FROM dq_scorecard WHERE run_id=(SELECT MAX(run_id) FROM dq_scorecard)"),
        ("Exceptions by reason", """SELECT source_name, reason_code, disposition, COUNT(*) AS records
            FROM dq_exception GROUP BY 1,2,3 ORDER BY 1,2"""),
        ("Warehouse row counts and payment total", " UNION ALL ".join(
            f"SELECT '{t}' AS table_name, COUNT(*) AS records FROM {t}" for t in
            ["patient", "patient_xref", "appointment", "visit", "lab_order", "prescription",
             "pharmacy_dispensing", "bill", "payment", "admission"]) +
            " UNION ALL SELECT 'successful_payment_total', SUM(amount) FROM payment WHERE payment_status='SUCCESS'")]:
        print(f"\n--- {title} ---")
        df = query(conn, sql)
        print(df.to_string(index=False) if len(df) else "(none)")
    conn.close()


def export_exceptions():
    conn = connect()
    OUT.mkdir(parents=True, exist_ok=True)
    query(conn, "SELECT * FROM dq_exception WHERE disposition IN ('QUARANTINED','REJECTED')").to_csv(OUT / "quarantine.csv", index=False)
    query(conn, "SELECT * FROM dq_exception WHERE disposition IN ('UNRESOLVED','CORRECTED')").to_csv(OUT / "unresolved_and_corrected.csv", index=False)
    conn.close()
    print(f"Wrote quarantine.csv and unresolved_and_corrected.csv to {OUT}")


def lineage():
    conn = connect()
    day = query(conn, "SELECT MAX(bill_date) AS d FROM bill").iat[0, 0]
    print(f"Lineage for KPI 'net revenue on {day}' -> record -> source file -> ETL run\n")
    print(query(conn, "SELECT SUM(net_amount) AS net_revenue, COUNT(*) AS bills FROM bill WHERE bill_date=%s", (day,)).to_string(index=False))
    print()
    print(query(conn, """SELECT b.bill_id, b.net_amount, b.source_file, b.run_id, r.batch_id, r.status
        FROM bill b JOIN etl_run r ON r.run_id=b.run_id AND r.source_name='bill'
        WHERE b.bill_date=%s ORDER BY b.bill_id LIMIT 10""", (day,)).to_string(index=False))
    conn.close()


def performance():
    conn = connect()
    sql = "SELECT COUNT(*), SUM(net_amount) FROM bill WHERE bill_date = '2026-11-15'"

    def measure(label):
        start = time.perf_counter()
        for _ in range(200):
            query(conn, sql)
        ms = (time.perf_counter() - start) * 1000 / 200
        plan = query(conn, "EXPLAIN " + sql)[["type", "key", "rows"]]
        print(f"\n{label}: average {ms:.2f} ms\n{plan.to_string(index=False)}")

    execute(conn, "ALTER TABLE bill DROP INDEX ix_bill_date")
    try:
        measure("WITHOUT index")
    finally:
        execute(conn, "ALTER TABLE bill ADD INDEX ix_bill_date (bill_date)")
    measure("WITH index ix_bill_date")
    conn.close()
