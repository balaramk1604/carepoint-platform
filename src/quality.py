"""Quality: batch scorecard, publication gate checks and management mart publishing."""
import pandas as pd
from .config import CFG
from .db import query, execute, executemany, run_sql_file
from .transform import business_key, parse_dates

EVENT_COL = {"appointment": "appointment_datetime", "visit": "checkin_time", "lab_order": "ordered_at",
             "prescription": "prescribed_at", "pharmacy_dispensing": "dispensed_at", "bill": "bill_date",
             "payment": "payment_datetime", "admission": "admitted_at"}


def scorecard(source, incoming, issues):
    """accepted + rejected + duplicate = total rows considered from this batch file."""
    total = len(incoming)
    keys = business_key(incoming, source)
    null_keys = sum(1 for r in issues if r[0] == source and r[2] == "NULL_PRIMARY_KEY")
    batch_keys = set(keys)
    mine = [r for r in issues if r[0] == source and r[1] in batch_keys and r[2] != "NULL_PRIMARY_KEY"]
    in_file_dups = int((keys.duplicated() & ~keys.str.startswith("|")).sum())     # repeated rows
    dup_keys = {r[1] for r in mine if r[4] == "QUARANTINED" and r[2].startswith("DUPLICATE_")
                and r[2] != "DUPLICATE_ROW"}                                          # repeated business events
    bad_keys = {r[1] for r in mine if r[4] == "QUARANTINED" and r[2] != "DUPLICATE_ROW"} - dup_keys
    unresolved = {r[1] for r in mine if r[4] == "UNRESOLVED" and
                  (r[3] == "CRITICAL" or r[2] in ("IDENTITY_COLLISION", "POSSIBLE_DUPLICATE"))}
    late = 0
    if source in EVENT_COL and total:
        lag = parse_dates(incoming["updated_at"]) - parse_dates(incoming[EVENT_COL[source]])
        late = int((lag.dt.days > CFG["thresholds"]["late_arrival_days"]).sum())
    rejected = len(bad_keys) + null_keys
    duplicates = len(dup_keys) + in_file_dups
    return {"total": total, "accepted": total - rejected - duplicates, "rejected": rejected,
            "duplicate_rows": duplicates, "unresolved": len(unresolved), "late_arriving": late}


def too_many_rejects(card):
    t = CFG["thresholds"]
    return card["total"] >= t["min_rows_for_gate"] and card["rejected"] / card["total"] > t["max_reject_rate"]


def post_load_checks(conn, clean):
    """Critical rules that must hold before management tables are refreshed."""
    failures = []
    checks = {
        "negative payment amount": "SELECT COUNT(*) FROM payment WHERE amount < 0",
        "bill total does not reconcile": """SELECT COUNT(*) FROM bill WHERE ABS(consultation_charge + lab_charge
            + pharmacy_charge - discount - net_amount) > 0.01""",
        "invalid chronology not flagged": """SELECT COUNT(*) FROM visit
            WHERE consultation_end < consultation_start AND chronology_valid = 1""",
    }
    for name, sql in checks.items():
        if query(conn, sql).iat[0, 0]:
            failures.append(name)
    if "payment" in clean:
        expected = round(float(clean["payment"].query("payment_status == 'SUCCESS'")["amount"].sum()), 2)
        actual = float(query(conn, "SELECT COALESCE(SUM(amount),0) FROM payment WHERE payment_status='SUCCESS'").iat[0, 0])
        if abs(expected - actual) > 0.01:
            failures.append(f"payment control total mismatch: source {expected} vs warehouse {actual}")
    return failures


def publish_marts(conn):
    """Build marts beside the live tables, then swap them in one atomic RENAME."""
    run_sql_file(conn, "04_marts.sql")
    for name in ("mart_department_daily", "mart_kpi"):
        execute(conn, f"CREATE TABLE IF NOT EXISTS {name} LIKE {name}_new")
        execute(conn, f"DROP TABLE IF EXISTS {name}_old")
        execute(conn, f"RENAME TABLE {name} TO {name}_old, {name}_new TO {name}")
        execute(conn, f"DROP TABLE {name}_old")
    conn.commit()
