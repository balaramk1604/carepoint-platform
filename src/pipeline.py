"""Orchestrates one ETL run: extract -> watermark -> transform -> gate -> load -> publish."""
import json
import logging
from datetime import datetime
import pandas as pd
from .config import CFG, OUT
from .db import connect, query, execute, executemany
from .extract import extract_batch
from .transform import transform, business_key, KEYS
from .load import upsert, track_department_history
from . import quality

BATCH_REASONS = ("DUPLICATE_ROW", "NULL_PRIMARY_KEY")


def get_logger():
    log = logging.getLogger("etl")
    if not log.handlers:
        OUT.mkdir(parents=True, exist_ok=True)
        fmt = logging.Formatter("%(asctime)s %(levelname)-7s %(message)s")
        for handler in (logging.StreamHandler(), logging.FileHandler(OUT / "etl.log", encoding="utf-8")):
            handler.setFormatter(fmt)
            log.addHandler(handler)
        log.setLevel(logging.INFO)
    return log


def read_landing(conn):
    df = query(conn, "SELECT source_name, row_json FROM stg_raw")
    return {name: pd.DataFrame([json.loads(j) for j in group["row_json"]])
            for name, group in df.groupby("source_name")}


def merge_candidate(current, incoming, source):
    """Upsert incoming rows into the landing copy; an older version never overwrites a newer one."""
    new = incoming[(incoming[KEYS[source]] != "").all(axis=1)]
    both = new if current is None else pd.concat([current, new], ignore_index=True)
    both = both.assign(_k=business_key(both, source))
    both = both.sort_values("updated_at", kind="stable").drop_duplicates("_k", keep="last")
    return both.drop(columns="_k").reset_index(drop=True).fillna("")


def save_landing(conn, source, merged, incoming):
    wanted = set(business_key(incoming, source))
    keys = business_key(merged, source)
    rows = [(source, k, r["updated_at"], json.dumps(r))
            for k, r in zip(keys, merged.to_dict("records")) if k in wanted]
    executemany(conn, """INSERT INTO stg_raw VALUES (%s,%s,%s,%s)
        ON DUPLICATE KEY UPDATE updated_at=VALUES(updated_at), row_json=VALUES(row_json)""", rows)


def batch_issues(source, incoming):
    found = []
    keys = business_key(incoming, source)
    empty = (incoming[KEYS[source]] == "").any(axis=1)
    for mask, reason, disposition in ((keys.duplicated() & ~empty, "DUPLICATE_ROW", "QUARANTINED"),
                                      (empty, "NULL_PRIMARY_KEY", "REJECTED")):
        for i in incoming[mask].index:
            found.append((source, keys[i], reason, "CRITICAL", disposition, "", incoming.at[i, "source_file"]))
    return found


def write_exceptions(conn, issues, run_id):
    executemany(conn, """INSERT IGNORE INTO dq_exception (source_name, business_key, reason_code, severity,
        disposition, detail, source_file, run_id) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                [(*row, run_id) for row in issues])


def record_run(conn, run_id, source, batch, mode, start, status, read=0, ins=0, upd=0, rej=0,
               file_hash=None, error=None):
    execute(conn, "REPLACE INTO etl_run VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (run_id, source, batch, mode, start, datetime.now(), status, int(read), ins, upd, int(rej),
             file_hash, error))


def add_patient_keys(conn, df):
    keys = query(conn, "SELECT patient_code, patient_key FROM patient")
    return df.assign(patient_key=df["patient_code"].map(dict(zip(keys["patient_code"], keys["patient_key"]))))


def load_source(conn, source, df, run_id):
    if source in ("appointment", "visit", "admission"):
        df = add_patient_keys(conn, df)
    if source == "patient":
        ins, upd = upsert(conn, "patient", df["patient"], run_id)
        upsert(conn, "patient_xref", add_patient_keys(conn, df["patient_xref"]), run_id)
        return ins, upd
    if source == "department":
        track_department_history(conn, df)
    return upsert(conn, CFG['targets'][source], df, run_id)


def run_etl(batch, full=False, fail_at=None):
    log = get_logger()
    mode = "full" if full or CFG["load"]["mode"] == "full" else "incremental"
    run_id = datetime.now().strftime("RUN%Y%m%d_%H%M%S_%f")[:26]
    log.info("RUN %s | batch=%s | mode=%s", run_id, batch, mode)
    files = extract_batch(batch)
    conn = connect()
    marks = dict(query(conn, "SELECT source_name, watermark FROM etl_watermark").values)
    loaded = set(map(tuple, query(conn, "SELECT source_name, file_hash FROM etl_run WHERE status='SUCCESS'").values))

    pending = {}
    for source, (df, file_hash) in files.items():
        if mode == "incremental":
            if (source, file_hash) in loaded:
                record_run(conn, run_id, source, batch, mode, datetime.now(), "SKIPPED", len(df),
                           file_hash=file_hash, error="Identical file already loaded")
                log.info("%-20s SKIPPED  identical file already loaded (%d rows)", source, len(df))
                continue
            if source in marks:
                df = df[df["updated_at"] > marks[source]]
        pending[source] = (df.reset_index(drop=True), file_hash, len(files[source][0]))
    conn.commit()
    if not pending:
        log.info("Nothing new to load. Warehouse unchanged.")
        conn.close()
        return "SKIPPED"

    landing = read_landing(conn)
    found = []
    for source, (df, _, _) in pending.items():
        landing[source] = merge_candidate(landing.get(source), df, source)
        found += batch_issues(source, df)
    clean, state_issues = transform(landing)
    issues = found + state_issues

    cards = {s: quality.scorecard(s, df, issues) for s, (df, _, _) in pending.items()}
    for source, c in cards.items():
        execute(conn, "REPLACE INTO dq_scorecard VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                (run_id, source, c["total"], c["accepted"], c["rejected"], c["duplicate_rows"],
                 c["unresolved"], c["late_arriving"]))
    blocked = [s for s, c in cards.items() if quality.too_many_rejects(c)]
    if blocked:
        message = "Reject rate above threshold in: " + ", ".join(blocked)
        for source, (df, file_hash, read) in pending.items():
            record_run(conn, run_id, source, batch, mode, datetime.now(), "BLOCKED", read,
                       rej=cards[source]["rejected"], file_hash=file_hash, error=message)
        execute(conn, "INSERT INTO publish_log VALUES (%s,NOW(),'BLOCKED',%s)", (run_id, message))
        conn.commit()
        conn.close()
        log.error("BATCH BLOCKED. %s. Warehouse and marts were NOT changed.", message)
        return "BLOCKED"

    status = "SUCCESS"
    for source in CFG["sources"]:          # parents before children
        if source not in pending:
            continue
        df, file_hash, read = pending[source]
        start = datetime.now()
        rejected = cards[source]["rejected"]
        if status == "FAILED":
            record_run(conn, run_id, source, batch, mode, start, "NOT_RUN", read, error="Earlier step failed")
            conn.commit()
            continue
        try:
            frame = clean if source == "patient" else clean[source]
            save_landing(conn, source, landing[source], df)
            ins, upd = load_source(conn, source, frame, run_id)
            if source == fail_at:
                raise RuntimeError(f"Simulated failure while loading {source}")
            record_run(conn, run_id, source, batch, mode, start, "SUCCESS", read, ins, upd, rejected, file_hash)
            high = max(df["updated_at"], default="")
            if high:
                execute(conn, """INSERT INTO etl_watermark VALUES (%s,%s)
                    ON DUPLICATE KEY UPDATE watermark = GREATEST(watermark, VALUES(watermark))""", (source, high))
            conn.commit()
            log.info("%-20s SUCCESS  read=%-6d inserted=%-6d updated=%-5d rejected=%d", source, read, ins, upd, rejected)
        except Exception as exc:
            conn.rollback()                 # this table is left exactly as it was
            record_run(conn, run_id, source, batch, mode, start, "FAILED", read, file_hash=file_hash,
                       error=str(exc)[:500])
            conn.commit()
            log.error("%-20s FAILED   %s (transaction rolled back)", source, exc)
            status = "FAILED"

    execute(conn, "DELETE FROM dq_exception WHERE reason_code NOT IN (%s,%s)", BATCH_REASONS)
    write_exceptions(conn, issues, run_id)
    conn.commit()

    failures = ["ETL step failed"] if status == "FAILED" else quality.post_load_checks(conn, clean)
    if failures:
        execute(conn, "INSERT INTO publish_log VALUES (%s,NOW(),'BLOCKED',%s)", (run_id, "; ".join(failures)[:500]))
        conn.commit()
        log.error("Marts NOT published: %s", "; ".join(failures))
        status = "FAILED"
    else:
        quality.publish_marts(conn)
        execute(conn, "INSERT INTO publish_log VALUES (%s,NOW(),'PUBLISHED','All checks passed')", (run_id,))
        conn.commit()
        log.info("Quality checks passed. Management marts published.")
    conn.close()
    return status
