"""Creates SYNTHETIC source files with deliberate data problems. No real patient data."""
import random
from datetime import datetime, timedelta
import pandas as pd
from .config import CFG, RAW

FMT = "%Y-%m-%d %H:%M:%S"
START = datetime(2026, 10, 1)
CUTOFF = datetime(2026, 12, 29, 23, 0)


def ts(d):
    return d.strftime(FMT) if d else ""


def stamp(event):
    """Source system update time, normally a few hours after the event."""
    return ts(min(event + timedelta(hours=random.randint(1, 20)), CUTOFF))


def messy_date(d):
    r = random.random()
    if r < 0.05:
        return d.strftime("%d/%m/%Y %H:%M")
    if r < 0.08:
        return d.strftime("%Y-%m-%dT%H:%M:%S")
    return ts(d)


def save(folder, source, rows):
    path = RAW / folder
    path.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(path / CFG["sources"][source], index=False)


def generate(seed=42):
    random.seed(seed)
    names = ["General Medicine", "Cardiology", "Orthopaedics", "Paediatrics", "ENT",
             "Dermatology", "Emergency", "Gynaecology", "Neurology", "Old Physiotherapy"]
    departments = [{"department_id": f"DEP{i:02d}", "department_name": n,
                    "department_type": "EMERGENCY" if n == "Emergency" else "CLINICAL",
                    "active_flag": "N" if i == 10 else "Y", "updated_at": ts(START)}
                   for i, n in enumerate(names, 1)]
    doctors = [{"doctor_id": f"DOC{i:03d}", "doctor_name_token": f"DR_TKN_{i:03d}",
                "department_id": f"DEP{(i - 1) % 9 + 1:02d}", "updated_at": ts(START)}
               for i in range(1, 46)]

    # ---- patients -------------------------------------------------------
    cities = ["Hyderabad", "Warangal", "Karimnagar", "Nizamabad", "Khammam"]

    def person(pid, system, n):
        reg = START - timedelta(days=random.randint(0, 300))
        return {"patient_id": pid, "source_system": system, "name_token": f"NM_{n:05d}",
                "dob": (datetime(1945, 1, 1) + timedelta(days=random.randint(0, 27000))).strftime("%Y-%m-%d"),
                "gender_code": random.choice(["M", "F", "M", "F", "male", "female", "O"]),
                "phone_token": f"PH_{n:06d}",
                "city": random.choice(cities) if random.random() > 0.03 else "",
                "registration_date": reg.strftime("%Y-%m-%d"), "updated_at": ts(reg)}

    patients = [person(f"P{n:05d}", "HIS", n) for n in range(1, 4901)]
    for k, base in enumerate(random.sample(patients[:4900], 200)):   # same person, 2nd system
        patients.append({**base, "patient_id": f"LB{k:04d}", "source_system": "LAB",
                         "gender_code": base["gender_code"].lower()})
    for k, base in enumerate(random.sample(patients[:4900], 40)):    # uncertain match
        patients.append({**base, "patient_id": f"PH{k:04d}", "source_system": "PHARMACY",
                         "phone_token": f"PH_9{k:05d}"})
    for k in range(1, 13):                                           # ID collision
        patients.append(person(f"P{k:05d}", "ER", 90000 + k))
    patients += random.sample(patients[:4900], 30)                   # exact duplicates

    people = [(p["patient_id"], p["source_system"]) for p in patients
              if p["source_system"] in ("HIS", "LAB", "ER")]

    # ---- appointments and visits ---------------------------------------
    appointments, visits = [], []

    def visit_row(n, appt_id, pid, system, dep, when):
        checkin = when + timedelta(minutes=random.randint(-20, 10))
        start = checkin + timedelta(minutes=random.randint(5, 75))
        end = start + timedelta(minutes=random.randint(5, 35))
        if random.random() < 0.008:
            end = start - timedelta(minutes=10)                      # impossible order
        return {"visit_id": f"V{n:06d}", "appointment_id": appt_id, "patient_id": pid,
                "source_system": system, "department_id": dep, "checkin_time": messy_date(checkin),
                "consultation_start": ts(start), "consultation_end": ts(end),
                "visit_status": random.choice(["COMPLETED", "Completed", "completed", "DONE"]),
                "updated_at": stamp(checkin)}

    for i in range(1, 8201):
        pid, system = random.choice(people)
        if i <= 40:
            pid, system = f"P{(i % 12) + 1:05d}", "ER" if i % 2 else "HIS"
        if random.random() < 0.01:
            pid, system = f"UNKNOWN{i}", "HIS"
        doc = random.choice(doctors)
        dep = doc["department_id"]
        when = START + timedelta(days=random.randint(0, 88), hours=random.randint(9, 17),
                                 minutes=random.choice([0, 15, 30, 45]))
        outcome = random.choices(["completed", "cancelled", "noshow"], [72, 16, 12])[0]
        status = random.choice({"completed": ["COMPLETED", "Completed", "comp"],
                                "cancelled": ["CANCELLED", "canceled", "Cancelled"],
                                "noshow": ["NO_SHOW", "No Show", "noshow"]}[outcome])
        dep_text = random.choice([dep] * 18 + [dep.lower(), f"DEP-{dep[3:]}"])
        appointments.append({"appointment_id": f"A{i:06d}", "patient_id": pid, "department_id": dep_text,
                             "doctor_id": doc["doctor_id"], "appointment_datetime": messy_date(when),
                             "status": status, "source_system": system, "updated_at": stamp(when)})
        if outcome == "completed":
            visits.append(visit_row(len(visits) + 1, f"A{i:06d}", pid, system, dep, when))
    for _ in range(600):                                             # walk-ins
        pid, system = random.choice(people)
        when = START + timedelta(days=random.randint(0, 88), hours=random.randint(0, 22))
        visits.append(visit_row(len(visits) + 1, "", pid, system, "DEP07", when))
    for v in random.sample(visits, 25):
        v["appointment_id"] = "A999999"                              # unmatched link
    appointments += random.sample(appointments, 80)                  # duplicate bookings

    # ---- clinical operations and money ---------------------------------
    labs, rx, disp, bills, pays, adm = [], [], [], [], [], []
    for v in visits:
        vid = v["visit_id"]
        base = datetime.strptime(v["updated_at"], FMT) - timedelta(hours=1)
        lab_charge = pharm = 0
        if random.random() < 0.55:
            ordered = base
            sample = ordered + timedelta(minutes=random.randint(10, 120))
            ready = sample + timedelta(hours=random.choice([2, 4, 6, 10, 20, 30, 50]))
            pending = random.random() < 0.05 or ready > CUTOFF
            lab_charge = random.choice([300, 500, 800, 1200])
            labs.append({"lab_order_id": f"L{len(labs) + 1:06d}",
                         "visit_id": "V999999" if random.random() < 0.01 else vid,
                         "test_code": random.choice(["CBC", "LFT", "KFT", "TSH", "XRAY", "ECG"]),
                         "ordered_at": ts(ordered), "sample_collected_at": ts(sample),
                         "result_ready_at": "" if pending else ts(ready),
                         "lab_status": "PENDING" if pending else random.choice(["COMPLETED", "Ready"]),
                         "updated_at": ts(ordered) if pending else ts(ready)})
        if random.random() < 0.72:
            qty = random.choice([5, 10, 14, 30])
            med = f"MED{random.randint(1, 60):03d}"
            pid = f"RX{len(rx) + 1:06d}"
            bad = random.random() < 0.008
            rx.append({"prescription_id": pid, "visit_id": vid, "medicine_code": med,
                       "prescribed_quantity": -qty if bad else qty, "prescribed_at": ts(base),
                       "prescription_status": "ACTIVE", "updated_at": stamp(base)})
            r = random.random()
            if r > 0.08 and not bad:
                given = qty // 2 if r < 0.18 else qty + 5 if r < 0.21 else qty
                pharm = given * random.choice([8, 12, 20])
                disp.append({"dispense_id": f"DS{len(disp) + 1:06d}", "prescription_id": pid,
                             "medicine_code": med, "dispensed_quantity": given,
                             "dispensed_at": ts(base + timedelta(hours=1)),
                             "dispense_status": "DISPENSED", "updated_at": stamp(base)})
        if v["department_id"] == "DEP07" and random.random() < 0.6 or random.random() < 0.06:
            admitted = base + timedelta(hours=1)
            out = admitted + timedelta(hours=random.randint(12, 140))
            pending = out > CUTOFF or random.random() < 0.05
            if random.random() < 0.012:
                out = admitted - timedelta(hours=5)
            adm.append({"admission_id": f"AD{len(adm) + 1:05d}", "patient_id": v["patient_id"],
                        "visit_id": vid, "source_system": v["source_system"],
                        "ward_id": f"W{random.randint(1, 8):02d}", "admitted_at": ts(admitted),
                        "discharged_at": "" if pending else ts(out),
                        "discharge_status": "ADMITTED" if pending else "DISCHARGED",
                        "updated_at": stamp(admitted)})
        if random.random() < 0.95:
            consult = random.choice([300, 500, 700])
            discount = random.choice([0, 0, 0, 50, 100])
            net = consult + lab_charge + pharm - discount
            bid = f"B{len(bills) + 1:06d}"
            bills.append({"bill_id": bid, "visit_id": vid, "bill_date": base.strftime("%Y-%m-%d"),
                          "consultation_charge": consult, "lab_charge": lab_charge,
                          "pharmacy_charge": pharm, "discount": discount,
                          "net_amount": net + 100 if random.random() < 0.01 else net,
                          "bill_status": "FINAL", "updated_at": stamp(base)})

            def pay(amount, status="SUCCESS", bill=bid):
                n = len(pays) + 1
                when = base + timedelta(hours=2)
                pays.append({"payment_id": f"PM{n:06d}", "bill_id": bill, "payment_datetime": ts(when),
                             "amount": amount, "payment_mode": random.choice(["UPI", "CARD", "CASH"]),
                             "payment_status": status, "transaction_reference": f"TXN{n:08d}",
                             "updated_at": stamp(base)})
            r = random.random()
            if r < 0.72:
                pay(net)
            elif r < 0.84:
                pay(round(net * 0.5, 2))
            elif r < 0.86:
                pay(net + 200)
            elif r < 0.90:
                pay(net, "FAILED")
                pay(net)

    for b in random.sample(bills, 40):                               # duplicate bills
        bills.append({**b, "bill_id": "D" + b["bill_id"][1:]})
    for k in range(40):                                              # orphan payments
        pays.append({**pays[k], "payment_id": f"PMO{k:04d}", "bill_id": "B999999",
                     "transaction_reference": f"TXNORPH{k:04d}"})
    for k, p in enumerate(random.sample(pays[:5000], 50)):           # duplicate transaction key
        pays.append({**p, "payment_id": f"PMD{k:04d}"})
    pays.append({**pays[1], "payment_id": "PMNEG1", "amount": -500, "transaction_reference": "TXNNEG1"})
    pays.append({**pays[2], "payment_id": "", "transaction_reference": "TXNNULL1"})
    pays += random.sample(pays[:5000], 40)                           # exact duplicate rows

    for name, rows in [("department", departments), ("doctor", doctors), ("patient", patients),
                       ("appointment", appointments), ("visit", visits), ("lab_order", labs),
                       ("prescription", rx), ("pharmacy_dispensing", disp), ("bill", bills),
                       ("payment", pays), ("admission", adm)]:
        save("batch1", name, rows)
        print(f"batch1/{CFG['sources'][name]:<28} {len(rows):>6} rows")
    incident_batches(departments, labs, rx, bills, pays, visits)


def incident_batches(departments, labs, rx, bills, pays, visits):
    """Small delta files that drive the incident cards."""
    new = "2026-12-30 09:00:00"
    late = [{**l, "result_ready_at": new, "lab_status": "COMPLETED", "updated_at": new}
            for l in labs if l["lab_status"] == "PENDING" and l["visit_id"] != "V999999"][:25]
    save("late_lab", "lab_order", late)
    save("duplicate_payment", "payment", pays)
    save("prescription_mismatch", "pharmacy_dispensing",
         [{"dispense_id": f"DSX{i:03d}",
           "prescription_id": "RX999999" if i <= 5 else rx[i]["prescription_id"],
           "medicine_code": "MED999", "dispensed_quantity": 10, "dispensed_at": new,
           "dispense_status": "DISPENSED", "updated_at": new} for i in range(1, 11)])
    fixed = []
    for b in [b for b in bills if b["bill_id"].startswith("B")][:30]:
        charge = b["consultation_charge"] + 250
        net = charge + b["lab_charge"] + b["pharmacy_charge"] - b["discount"]
        fixed.append({**b, "consultation_charge": charge, "net_amount": net,
                      "bill_status": "CORRECTED", "updated_at": new})
    save("billing_correction", "bill", fixed)
    bad_time = [{**v, "visit_id": f"VX{i:04d}", "appointment_id": "",
                 "consultation_start": "2026-12-28 11:00:00", "consultation_end": "2026-12-28 10:00:00",
                 "checkin_time": "2026-12-28 10:30:00", "updated_at": new}
                for i, v in enumerate(visits[:8])]
    save("invalid_chronology", "visit", bad_time)
    good = [{"payment_id": f"PMN{i:04d}", "bill_id": bills[i]["bill_id"], "payment_datetime": new,
             "amount": 100, "payment_mode": "UPI", "payment_status": "SUCCESS",
             "transaction_reference": f"TXNNEW{i:04d}", "updated_at": new} for i in range(100)]
    save("bad_payments", "payment", [{**p, "amount": -100} if i % 5 < 2 else p for i, p in enumerate(good)])
    save("fixed_payments", "payment", good)
    renamed = [dict(d) for d in departments]
    renamed[2].update(department_name="Orthopaedics and Sports Medicine", updated_at=new)
    save("scd_department", "department", renamed)
