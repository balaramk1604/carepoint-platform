# Source to target mapping

| Source file | Target table | Business key | Main rules |
|---|---|---|---|
| department_master.csv | department, department_history | department_id | SCD Type 2 history |
| doctor_master.csv (added by us, the warehouse needs doctors) | doctor | doctor_id | department must exist |
| patient_master.csv | patient, patient_xref | source_system + patient_id | merge only on phone + DOB + gender |
| appointments.csv | appointment | appointment_id | duplicate bookings quarantined |
| visits.csv | visit | visit_id | bad appointment link set NULL; chronology flag |
| lab_orders.csv | lab_order | lab_order_id | bad visit link set NULL; late result warning |
| prescriptions.csv | prescription | prescription_id | quantity > 0, visit must exist |
| pharmacy_dispensing.csv | pharmacy_dispensing | dispense_id | Rx and medicine code must match |
| bills.csv | bill | bill_id | net = consultation + lab + pharmacy - discount |
| payments.csv | payment | payment_id, unique transaction_reference | no negatives; orphans kept with NULL bill_id |
| admissions_discharge.csv | admission | admission_id | chronology and pending discharge flags |

Columns keep their source names. We added source_system (patient, visit, admission) and updated_at (all files)
for identity resolution and incremental loading.

## Dispositions
CORRECTED (value fixed), UNRESOLVED (loaded and flagged), QUARANTINED (kept out, reason code), REJECTED (no primary key).
