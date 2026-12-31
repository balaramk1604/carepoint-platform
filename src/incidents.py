"""Runs an incident card with before/after evidence saved to outputs/evidence/."""
import contextlib
import io
import sys
from .config import OUT
from .db import connect, query
from .pipeline import run_etl

PAY = "SELECT COUNT(*) AS payments, SUM(amount) AS success_total FROM payment WHERE payment_status='SUCCESS'"
INCIDENTS = {
    "identity": ("Patient identity collision", [], """SELECT x.source_system, x.patient_id, x.patient_key, x.match_status, p.dob, p.gender_code
        FROM patient_xref x JOIN patient p USING(patient_key) WHERE x.patient_id IN ('P00001','P00002')
        ORDER BY x.patient_id, x.source_system"""),
    "late_lab": ("Late laboratory result", ["late_lab"], """SELECT lab_status, COUNT(*) AS orders FROM lab_order GROUP BY lab_status"""),
    "duplicate_payment": ("Duplicate payment file", ["duplicate_payment"], PAY),
    "prescription_mismatch": ("Prescription mismatch", ["prescription_mismatch"], """SELECT reason_code, COUNT(*) AS records FROM dq_exception
        WHERE source_name='pharmacy_dispensing' GROUP BY reason_code"""),
    "billing_correction": ("Billing correction", ["billing_correction"], """SELECT recon_status, COUNT(*) AS bills, SUM(balance) AS balance
        FROM v_bill_reconciliation GROUP BY recon_status"""),
    "chronology": ("Invalid chronology", ["invalid_chronology"], """SELECT chronology_valid, COUNT(*) AS visits,
        ROUND(AVG(CASE WHEN chronology_valid=1 THEN TIMESTAMPDIFF(MINUTE,consultation_start,consultation_end) END),2) AS kpi_avg_consult_min
        FROM visit GROUP BY chronology_valid"""),
    "bad_batch": ("Quality gate blocks a bad batch, then corrected rerun", ["bad_payments", "fixed_payments", "fixed_payments"], PAY),
    "scd": ("SCD Type 2 department change", ["scd_department"], """SELECT department_id, department_name, effective_from, effective_to, current_flag
        FROM department_history WHERE department_id='DEP03' ORDER BY history_key"""),
}


class Tee(io.StringIO):
    def write(self, text):
        sys.__stdout__.write(text)
        return super().write(text)


def show(title, sql):
    conn = connect()
    print(f"\n--- {title} ---\n{query(conn, sql).to_string(index=False)}")
    conn.close()


def run(name):
    if name not in INCIDENTS:
        print("Choose one of:", ", ".join(INCIDENTS))
        return
    title, batches, sql = INCIDENTS[name]
    buffer = Tee()
    with contextlib.redirect_stdout(buffer):
        print(f"===== INCIDENT: {title} =====")
        show("BEFORE" if batches else "EVIDENCE: same ID, different people, different patient_key", sql)
        for batch in batches:
            print(f"\n>>> loading batch '{batch}' (see log lines)")
            print("Result:", run_etl(batch))
            show(f"AFTER {batch}", sql)
    folder = OUT / "evidence"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"incident_{name}.txt").write_text(buffer.getvalue(), encoding="utf-8")
