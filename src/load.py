"""Load: idempotent upserts on business keys. The caller owns the transaction."""
import hashlib
from datetime import datetime
import pandas as pd
from .db import query, execute, executemany

BUSINESS_KEY = {"department": ["department_id"], "doctor": ["doctor_id"], "patient": ["patient_code"],
                "patient_xref": ["source_system", "patient_id"], "appointment": ["appointment_id"],
                "visit": ["visit_id"], "lab_order": ["lab_order_id"], "prescription": ["prescription_id"],
                "pharmacy_dispensing": ["dispense_id"], "bill": ["bill_id"], "payment": ["payment_id"],
                "admission": ["admission_id"]}
META = {"source_file", "run_id", "row_hash"}


def clean_value(value, sql_type):
    if value is None or (not isinstance(value, str) and pd.isna(value)) or value == "":
        return None
    if sql_type == "datetime":
        return pd.Timestamp(value).to_pydatetime()
    if sql_type == "date":
        return pd.Timestamp(value).date()
    if sql_type == "decimal":
        return round(float(value), 2)
    if sql_type in ("int", "tinyint"):
        return int(value)
    return str(value)


def table_columns(conn, table):
    df = query(conn, """SELECT COLUMN_NAME AS c, DATA_TYPE AS t, EXTRA AS e FROM information_schema.columns
                        WHERE table_schema = DATABASE() AND table_name = %s ORDER BY ORDINAL_POSITION""", (table,))
    return [(r.c, r.t if isinstance(r.t, str) else r.t.decode())
            for r in df.itertuples() if "auto_increment" not in str(r.e)]


def upsert(conn, table, df, run_id):
    """Insert new business keys, update changed rows, leave identical rows alone."""
    columns = table_columns(conn, table)
    names = [c for c, _ in columns]
    keys = BUSINESS_KEY[table]
    existing = query(conn, f"SELECT {', '.join(keys)}, row_hash FROM {table}")
    existing = {tuple(str(v) for v in row[:-1]): row[-1] for row in existing.itertuples(index=False)}
    inserts, updates = [], []
    for record in df.to_dict("records"):
        row = {c: clean_value(record.get(c), t) for c, t in columns if c not in META}
        digest = hashlib.md5("|".join(str(row[c]) for c in row).encode()).hexdigest()
        row.update(source_file=record.get("source_file"), run_id=run_id, row_hash=digest)
        key = tuple(str(row[k]) for k in keys)
        if key not in existing:
            inserts.append(tuple(row[c] for c in names))
        elif existing[key] != digest:
            updates.append(tuple(row[c] for c in names) + tuple(row[k] for k in keys))
    marks = ", ".join(["%s"] * len(names))
    executemany(conn, f"INSERT INTO {table} ({', '.join(names)}) VALUES ({marks})", inserts)
    if updates:
        sets = ", ".join(f"{c}=%s" for c in names)
        where = " AND ".join(f"{k}=%s" for k in keys)
        cur = conn.cursor()
        for values in updates:
            cur.execute(f"UPDATE {table} SET {sets} WHERE {where}", values)
        cur.close()
    return len(inserts), len(updates)


def track_department_history(conn, df):
    """SCD Type 2: close the old version and open a new one when attributes change."""
    attrs = ["department_name", "department_type", "active_flag"]
    current = query(conn, "SELECT * FROM department_history WHERE current_flag = 1")
    current = {r["department_id"]: r for r in current.to_dict("records")}
    for row in df.to_dict("records"):
        old = current.get(row["department_id"])
        if old and all(old[a] == row[a] for a in attrs):
            continue
        effective = clean_value(row.get("updated_at"), "datetime") or datetime.now()
        if old:
            execute(conn, "UPDATE department_history SET effective_to=%s, current_flag=0 WHERE history_key=%s",
                    (effective, old["history_key"]))
        execute(conn, """INSERT INTO department_history (department_id, department_name, department_type,
                         active_flag, effective_from, current_flag) VALUES (%s,%s,%s,%s,%s,1)""",
                (row["department_id"], *[row[a] for a in attrs], effective))
