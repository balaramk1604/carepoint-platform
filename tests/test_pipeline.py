import os
import pandas as pd
import pytest

os.environ["CP_DB"] = "carepoint_test"      # tests never touch the demo database
from src import db
from src.pipeline import run_etl
from src.transform import transform, std_status, parse_dates


def frame(rows):
    return pd.DataFrame(rows).assign(source_file="test")


def patient(pid, system, phone, dob="1990-01-01", name="N1"):
    return dict(patient_id=pid, source_system=system, name_token=name, dob=dob, gender_code="F",
                phone_token=phone, city="X", registration_date="2026-01-01", updated_at="2026-01-01 00:00:00")


def test_status_and_dates():
    assert std_status("No Show") == "NO_SHOW" and std_status("canceled") == "CANCELLED"
    assert parse_dates(pd.Series(["05/10/2026 09:30"]))[0] == pd.Timestamp("2026-10-05 09:30")


def test_identity_never_merges_on_name_alone():
    clean, _ = transform({"patient": frame([patient("P1", "HIS", "A"), patient("L1", "LAB", "A"),
                                            patient("R1", "ER", "B")])})
    codes = clean["patient_xref"].set_index("patient_id")["patient_code"]
    assert codes["P1"] == codes["L1"] and codes["P1"] != codes["R1"]


def test_negative_and_duplicate_payments_quarantined():
    base = dict(bill_id="", payment_datetime="2026-10-01 10:00:00", payment_mode="UPI",
                payment_status="SUCCESS", updated_at="2026-10-01 10:00:00")
    clean, issues = transform({"payment": frame([
        {**base, "payment_id": "1", "amount": "10", "transaction_reference": "T1"},
        {**base, "payment_id": "2", "amount": "10", "transaction_reference": "T1"},
        {**base, "payment_id": "3", "amount": "-5", "transaction_reference": "T3"}])})
    assert list(clean["payment"]["payment_id"]) == ["1"]
    assert {r[2] for r in issues} >= {"DUPLICATE_TRANSACTION", "NEGATIVE_OR_INVALID_NUMBER"}


def test_rerun_is_idempotent():
    from src.generate_data import generate
    from src.config import RAW
    if not (RAW / "batch1").exists():
        generate()
    db.init_database()
    sql = "SELECT COUNT(*) AS n, SUM(amount) AS total FROM payment"
    assert run_etl("batch1") == "SUCCESS"
    conn = db.connect()
    first = db.query(conn, sql).values.tolist()
    conn.close()
    assert run_etl("batch1", full=True) == "SUCCESS"
    conn = db.connect()
    assert db.query(conn, sql).values.tolist() == first
    assert db.query(conn, "SELECT COALESCE(SUM(inserted+updated),0) AS n FROM etl_run WHERE load_mode='full'").iat[0, 0] == 0
    conn.close()
