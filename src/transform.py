"""Transform: standardise, resolve patient identity, validate references.

transform() is a pure function (no database), so it is easy to unit test.
Dispositions: CORRECTED, QUARANTINED, UNRESOLVED, REJECTED (+ WARNING flags).
"""
import pandas as pd
from .config import CFG

KEYS = {"department": ["department_id"], "doctor": ["doctor_id"],
        "patient": ["source_system", "patient_id"], "appointment": ["appointment_id"],
        "visit": ["visit_id"], "lab_order": ["lab_order_id"], "prescription": ["prescription_id"],
        "pharmacy_dispensing": ["dispense_id"], "bill": ["bill_id"], "payment": ["payment_id"],
        "admission": ["admission_id"]}

DATE_COLS = {"appointment": ["appointment_datetime"],
             "visit": ["checkin_time", "consultation_start", "consultation_end"],
             "lab_order": ["ordered_at", "sample_collected_at", "result_ready_at"],
             "prescription": ["prescribed_at"], "pharmacy_dispensing": ["dispensed_at"],
             "bill": ["bill_date"], "payment": ["payment_datetime"],
             "admission": ["admitted_at", "discharged_at"],
             "patient": ["dob", "registration_date"]}

STATUS = {"completed": "COMPLETED", "comp": "COMPLETED", "done": "COMPLETED", "ready": "COMPLETED",
          "cancelled": "CANCELLED", "canceled": "CANCELLED", "noshow": "NO_SHOW", "pending": "PENDING",
          "active": "ACTIVE", "dispensed": "DISPENSED", "final": "FINAL", "corrected": "CORRECTED",
          "success": "SUCCESS", "failed": "FAILED", "admitted": "ADMITTED", "discharged": "DISCHARGED"}

STATUS_COLS = {"appointment": "status", "visit": "visit_status", "lab_order": "lab_status",
               "prescription": "prescription_status", "pharmacy_dispensing": "dispense_status",
               "bill": "bill_status", "payment": "payment_status", "admission": "discharge_status"}

FORMATS = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d/%m/%Y %H:%M", "%Y-%m-%dT%H:%M:%S"]


def parse_dates(series):
    out = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    for fmt in FORMATS:
        out = out.fillna(pd.to_datetime(series, format=fmt, errors="coerce"))
    return out


def business_key(df, source):
    cols = KEYS[source]
    key = df[cols[0]].astype(str)
    for col in cols[1:]:
        key = key + "|" + df[col].astype(str)
    return key


def std_status(value):
    key = value.lower().replace(" ", "").replace("_", "").replace("-", "")
    return STATUS.get(key)


def std_department(series):
    digits = series.str.upper().str.extract(r"^DEP[-_ ]?(\d+)$")[0]
    return ("DEP" + digits.str.zfill(2)).fillna(series)


class Issues:
    def __init__(self):
        self.rows = []

    def add(self, source, df, mask, reason, severity, disposition, detail=""):
        for row in df[mask].to_dict("records"):
            key = "|".join(str(row.get(c, "")) for c in KEYS[source])
            self.rows.append((source, key, reason, severity, disposition, detail, row.get("source_file", "")))

    def quarantine(self, source, df, mask, reason, detail=""):
        self.add(source, df, mask, reason, "CRITICAL", "QUARANTINED", detail)
        return df[~mask].copy()


def standardise(source, df, issues):
    df = df.copy()
    if "department_id" in df:
        fixed = std_department(df["department_id"])
        issues.add(source, df, fixed != df["department_id"], "DEPT_CODE_FORMAT", "WARNING", "CORRECTED")
        df["department_id"] = fixed
    for col in DATE_COLS.get(source, []):
        raw = df[col]
        df[col] = parse_dates(raw)
        issues.add(source, df, (raw != "") & df[col].isna(), "BAD_DATE_" + col.upper(), "WARNING", "UNRESOLVED")
        odd = raw.str.contains("/|T", regex=True)
        issues.add(source, df, odd & df[col].notna(), "DATE_FORMAT", "WARNING", "CORRECTED")
    col = STATUS_COLS.get(source)
    if col:
        mapped = df[col].map(std_status)
        df = issues.quarantine(source, df.assign(**{col: mapped.fillna(df[col])}), mapped.isna(), "INVALID_STATUS")
    return df


def resolve_patients(df, issues):
    """Auto-merge only when phone token + DOB + gender all match. Never on name alone."""
    df = df.copy()
    g = df["gender_code"].str.upper().str[:1]
    df["gender_code"] = g.where(g.isin(["M", "F", "O"]), "U")
    for col in ("city", "phone_token"):
        issues.add("patient", df, df[col] == "", "MISSING_" + col.upper(), "WARNING", "UNRESOLVED")
    priority = df["source_system"].map({"HIS": 0}).fillna(1)
    df = df.assign(_p=priority).sort_values(["_p", "source_system", "patient_id"])
    own = df["source_system"] + "-" + df["patient_id"]
    rule_key = df["phone_token"] + "|" + df["dob"].astype(str) + "|" + df["gender_code"]
    usable = (df["phone_token"] != "") & df["dob"].notna()
    anchor = own.groupby(rule_key).transform("first").where(usable, own)
    df["patient_code"] = "CP-" + anchor
    df["match_rule"] = (own == anchor).map({True: "PRIMARY", False: "PHONE_DOB_GENDER"})
    df["match_status"] = "MATCHED"
    # same name + DOB but not merged -> needs human review
    named = df["name_token"] + "|" + df["dob"].astype(str)
    possible = df.groupby(named)["patient_code"].transform("nunique") > 1
    df.loc[possible, "match_status"] = "REVIEW"
    issues.add("patient", df, possible, "POSSIBLE_DUPLICATE", "WARNING", "UNRESOLVED",
               "Same name and DOB, different phone. Not merged.")
    # one patient_id used for different people by different systems
    collision = df.groupby("patient_id")["patient_code"].transform("nunique") > 1
    df.loc[collision, "match_status"] = "ID_COLLISION"
    issues.add("patient", df, collision, "IDENTITY_COLLISION", "WARNING", "UNRESOLVED",
               "Patient ID reused by another source for a different person. Not merged.")
    return df.drop(columns="_p")


def attach_patient(source, df, xref, issues):
    lookup = {(r.source_system, r.patient_id): r.patient_code for r in xref.itertuples()}
    df["patient_code"] = [lookup.get((s, p)) for s, p in zip(df["source_system"], df["patient_id"])]
    issues.add(source, df, df["patient_code"].isna(), "UNKNOWN_PATIENT", "CRITICAL", "UNRESOLVED")
    return df


def link(source, df, col, valid, reason, issues, required=False):
    """Check a foreign key. Invalid optional links are kept as source_<col> and set to NULL."""
    bad = (df[col] != "") & ~df[col].isin(valid)
    if required:
        return issues.quarantine(source, df, bad | (df[col] == ""), reason)
    df["source_" + col] = df[col].where(df[col] != "", None)
    issues.add(source, df, bad, reason, "CRITICAL", "UNRESOLVED")
    df[col] = df[col].where(~bad & (df[col] != ""), None)
    return df


def money(source, df, cols, issues):
    for col in cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    bad = df[cols].isna().any(axis=1) | (df[cols] < 0).any(axis=1)
    return issues.quarantine(source, df, bad, "NEGATIVE_OR_INVALID_NUMBER")


def transform(raw):
    """raw: {source: DataFrame of text}. Returns (clean frames, list of issues)."""
    issues, out = Issues(), {}
    frames = {}
    for source, df in raw.items():
        empty_key = (df[KEYS[source]] == "").any(axis=1)
        issues.add(source, df, empty_key, "NULL_PRIMARY_KEY", "CRITICAL", "REJECTED")
        frames[source] = standardise(source, df[~empty_key], issues)

    def get(source):
        return frames.get(source)

    out["department"] = get("department")
    deps = set(out["department"]["department_id"]) if get("department") is not None else set()
    inactive = set()
    if deps:
        inactive = set(out["department"].query("active_flag == 'N'")["department_id"])
    if get("doctor") is not None:
        out["doctor"] = link("doctor", get("doctor"), "department_id", deps, "UNKNOWN_DEPARTMENT", issues, True)
    doctors = set(out["doctor"]["doctor_id"]) if "doctor" in out else set()

    xref = pd.DataFrame(columns=["source_system", "patient_id", "patient_code"])
    if get("patient") is not None:
        xref = resolve_patients(get("patient"), issues)
        out["patient_xref"] = xref
        out["patient"] = xref.drop_duplicates("patient_code").copy()

    if get("appointment") is not None:
        df = get("appointment")
        booking = ["patient_id", "source_system", "doctor_id", "appointment_datetime"]
        dup = df.sort_values("appointment_id").duplicated(booking).reindex(df.index)
        df = issues.quarantine("appointment", df, dup, "DUPLICATE_BOOKING")
        df = attach_patient("appointment", df, xref, issues)
        df = link("appointment", df, "department_id", deps, "UNKNOWN_DEPARTMENT", issues)
        df = link("appointment", df, "doctor_id", doctors, "UNKNOWN_DOCTOR", issues)
        issues.add("appointment", df, df["department_id"].isin(inactive), "INACTIVE_DEPARTMENT", "WARNING", "UNRESOLVED")
        out["appointment"] = df
    appts = set(out["appointment"]["appointment_id"]) if "appointment" in out else set()

    if get("visit") is not None:
        df = attach_patient("visit", get("visit"), xref, issues)
        df = link("visit", df, "appointment_id", appts, "UNKNOWN_APPOINTMENT", issues)
        df = link("visit", df, "department_id", deps, "UNKNOWN_DEPARTMENT", issues)
        bad = (df["consultation_end"] < df["consultation_start"]) | (df["consultation_start"] < df["checkin_time"])
        df["chronology_valid"] = (~bad).astype(int)
        issues.add("visit", df, bad, "INVALID_CHRONOLOGY", "CRITICAL", "UNRESOLVED", "Excluded from time KPIs")
        out["visit"] = df
    visits = set(out["visit"]["visit_id"]) if "visit" in out else set()

    if get("lab_order") is not None:
        df = link("lab_order", get("lab_order"), "visit_id", visits, "UNKNOWN_VISIT", issues)
        bad = (df["result_ready_at"] < df["ordered_at"]) | (df["sample_collected_at"] < df["ordered_at"])
        df["chronology_valid"] = (~bad).astype(int)
        issues.add("lab_order", df, bad, "INVALID_CHRONOLOGY", "CRITICAL", "UNRESOLVED")
        hours = (df["result_ready_at"] - df["ordered_at"]).dt.total_seconds() / 3600
        issues.add("lab_order", df, hours > CFG["thresholds"]["lab_late_hours"], "LATE_RESULT", "WARNING", "UNRESOLVED")
        out["lab_order"] = df

    if get("prescription") is not None:
        df = money("prescription", get("prescription"), ["prescribed_quantity"], issues)
        df = df[df["prescribed_quantity"] >= 0]
        zero = df["prescribed_quantity"] == 0
        df = issues.quarantine("prescription", df, zero, "ZERO_QUANTITY")
        df = link("prescription", df, "visit_id", visits, "UNKNOWN_VISIT", issues, True)
        dup = df.sort_values("prescription_id").duplicated(["visit_id", "medicine_code", "prescribed_at"]).reindex(df.index)
        out["prescription"] = issues.quarantine("prescription", df, dup, "DUPLICATE_PRESCRIPTION")

    if get("pharmacy_dispensing") is not None:
        df = money("pharmacy_dispensing", get("pharmacy_dispensing"), ["dispensed_quantity"], issues)
        rx = out.get("prescription")
        meds = dict(zip(rx["prescription_id"], rx["medicine_code"])) if rx is not None else {}
        df = issues.quarantine("pharmacy_dispensing", df, ~df["prescription_id"].isin(meds), "UNMATCHED_PRESCRIPTION")
        wrong = df["prescription_id"].map(meds) != df["medicine_code"]
        out["pharmacy_dispensing"] = issues.quarantine("pharmacy_dispensing", df, wrong, "MEDICINE_MISMATCH")

    if get("bill") is not None:
        charges = ["consultation_charge", "lab_charge", "pharmacy_charge", "discount", "net_amount"]
        df = money("bill", get("bill"), charges, issues)
        df = link("bill", df, "visit_id", visits, "UNKNOWN_VISIT", issues, True)
        dup = df.sort_values("bill_id").duplicated("visit_id").reindex(df.index)
        df = issues.quarantine("bill", df, dup, "DUPLICATE_BILL")
        correct = (df["consultation_charge"] + df["lab_charge"] + df["pharmacy_charge"] - df["discount"]).round(2)
        wrong = (correct - df["net_amount"]).abs() > 0.01
        issues.add("bill", df, wrong, "NET_AMOUNT_MISMATCH", "WARNING", "CORRECTED", "net_amount recalculated")
        df["net_amount"] = correct
        out["bill"] = df
    bills = set(out["bill"]["bill_id"]) if "bill" in out else set()

    if get("payment") is not None:
        df = money("payment", get("payment"), ["amount"], issues)
        dup = df.sort_values("payment_id").duplicated("transaction_reference").reindex(df.index)
        df = issues.quarantine("payment", df, dup, "DUPLICATE_TRANSACTION")
        out["payment"] = link("payment", df, "bill_id", bills, "ORPHAN_PAYMENT", issues)

    if get("admission") is not None:
        df = attach_patient("admission", get("admission"), xref, issues)
        df = link("admission", df, "visit_id", visits, "UNKNOWN_VISIT", issues)
        bad = df["discharged_at"] < df["admitted_at"]
        df["chronology_valid"] = (~bad).astype(int)
        issues.add("admission", df, bad, "INVALID_CHRONOLOGY", "CRITICAL", "UNRESOLVED", "Excluded from stay KPIs")
        issues.add("admission", df, df["discharged_at"].isna(), "PENDING_DISCHARGE", "WARNING", "UNRESOLVED")
        out["admission"] = df

    return {k: v for k, v in out.items() if v is not None}, issues.rows
