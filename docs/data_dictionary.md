# Data dictionary

source_file, run_id and row_hash are lineage columns. patient_key is a surrogate key.

## patient
Grain: one canonical person

| column | type | key | nullable |
|---|---|---|---|
| patient_key | int | PRI | NO |
| patient_code | varchar(40) | UNI | NO |
| name_token | varchar(30) |  | YES |
| dob | date |  | YES |
| gender_code | char(1) |  | YES |
| phone_token | varchar(30) |  | YES |
| city | varchar(40) |  | YES |
| registration_date | date |  | YES |
| updated_at | datetime |  | YES |
| source_file | varchar(120) |  | YES |
| run_id | varchar(40) |  | YES |
| row_hash | char(32) |  | YES |

## patient_xref
Grain: one source system patient ID

| column | type | key | nullable |
|---|---|---|---|
| xref_key | int | PRI | NO |
| source_system | varchar(20) | MUL | NO |
| patient_id | varchar(30) |  | NO |
| patient_key | int | MUL | NO |
| match_rule | varchar(30) |  | YES |
| match_status | varchar(20) |  | YES |
| source_file | varchar(120) |  | YES |
| run_id | varchar(40) |  | YES |
| row_hash | char(32) |  | YES |

## department
Grain: one department

| column | type | key | nullable |
|---|---|---|---|
| department_key | int | PRI | NO |
| department_id | varchar(10) | UNI | NO |
| department_name | varchar(80) |  | NO |
| department_type | varchar(20) |  | YES |
| active_flag | char(1) |  | NO |
| updated_at | datetime |  | YES |
| source_file | varchar(120) |  | YES |
| run_id | varchar(40) |  | YES |
| row_hash | char(32) |  | YES |

## department_history
Grain: one version of a department (SCD2)

| column | type | key | nullable |
|---|---|---|---|
| history_key | int | PRI | NO |
| department_id | varchar(10) | MUL | NO |
| department_name | varchar(80) |  | YES |
| department_type | varchar(20) |  | YES |
| active_flag | char(1) |  | YES |
| effective_from | datetime |  | NO |
| effective_to | datetime |  | YES |
| current_flag | tinyint |  | NO |

## doctor
Grain: one doctor

| column | type | key | nullable |
|---|---|---|---|
| doctor_key | int | PRI | NO |
| doctor_id | varchar(10) | UNI | NO |
| doctor_name_token | varchar(30) |  | YES |
| department_id | varchar(10) | MUL | NO |
| updated_at | datetime |  | YES |
| source_file | varchar(120) |  | YES |
| run_id | varchar(40) |  | YES |
| row_hash | char(32) |  | YES |

## appointment
Grain: one booking

| column | type | key | nullable |
|---|---|---|---|
| appointment_key | int | PRI | NO |
| appointment_id | varchar(20) | UNI | NO |
| patient_key | int | MUL | YES |
| patient_id | varchar(30) |  | YES |
| source_system | varchar(20) |  | YES |
| department_id | varchar(10) | MUL | YES |
| source_department_id | varchar(20) |  | YES |
| doctor_id | varchar(10) | MUL | YES |
| source_doctor_id | varchar(20) |  | YES |
| appointment_datetime | datetime | MUL | YES |
| status | varchar(20) |  | YES |
| updated_at | datetime |  | YES |
| source_file | varchar(120) |  | YES |
| run_id | varchar(40) |  | YES |
| row_hash | char(32) |  | YES |

## visit
Grain: one hospital visit

| column | type | key | nullable |
|---|---|---|---|
| visit_key | int | PRI | NO |
| visit_id | varchar(20) | UNI | NO |
| appointment_id | varchar(20) | MUL | YES |
| source_appointment_id | varchar(20) |  | YES |
| patient_key | int | MUL | YES |
| patient_id | varchar(30) |  | YES |
| source_system | varchar(20) |  | YES |
| department_id | varchar(10) | MUL | YES |
| source_department_id | varchar(20) |  | YES |
| checkin_time | datetime | MUL | YES |
| consultation_start | datetime |  | YES |
| consultation_end | datetime |  | YES |
| visit_status | varchar(20) |  | YES |
| chronology_valid | tinyint |  | YES |
| updated_at | datetime |  | YES |
| source_file | varchar(120) |  | YES |
| run_id | varchar(40) |  | YES |
| row_hash | char(32) |  | YES |

## lab_order
Grain: one ordered test

| column | type | key | nullable |
|---|---|---|---|
| lab_order_key | int | PRI | NO |
| lab_order_id | varchar(20) | UNI | NO |
| visit_id | varchar(20) | MUL | YES |
| source_visit_id | varchar(20) |  | YES |
| test_code | varchar(20) |  | YES |
| ordered_at | datetime |  | YES |
| sample_collected_at | datetime |  | YES |
| result_ready_at | datetime |  | YES |
| lab_status | varchar(20) | MUL | YES |
| chronology_valid | tinyint |  | YES |
| updated_at | datetime |  | YES |
| source_file | varchar(120) |  | YES |
| run_id | varchar(40) |  | YES |
| row_hash | char(32) |  | YES |

## prescription
Grain: one medicine on a visit

| column | type | key | nullable |
|---|---|---|---|
| prescription_key | int | PRI | NO |
| prescription_id | varchar(20) | UNI | NO |
| visit_id | varchar(20) | MUL | NO |
| medicine_code | varchar(20) |  | NO |
| prescribed_quantity | decimal(10,2) |  | NO |
| prescribed_at | datetime |  | YES |
| prescription_status | varchar(20) |  | YES |
| updated_at | datetime |  | YES |
| source_file | varchar(120) |  | YES |
| run_id | varchar(40) |  | YES |
| row_hash | char(32) |  | YES |

## pharmacy_dispensing
Grain: one dispensing event

| column | type | key | nullable |
|---|---|---|---|
| dispensing_key | int | PRI | NO |
| dispense_id | varchar(20) | UNI | NO |
| prescription_id | varchar(20) | MUL | NO |
| medicine_code | varchar(20) |  | NO |
| dispensed_quantity | decimal(10,2) |  | NO |
| dispensed_at | datetime |  | YES |
| dispense_status | varchar(20) |  | YES |
| updated_at | datetime |  | YES |
| source_file | varchar(120) |  | YES |
| run_id | varchar(40) |  | YES |
| row_hash | char(32) |  | YES |

## admission
Grain: one inpatient stay

| column | type | key | nullable |
|---|---|---|---|
| admission_key | int | PRI | NO |
| admission_id | varchar(20) | UNI | NO |
| patient_key | int | MUL | YES |
| patient_id | varchar(30) |  | YES |
| source_system | varchar(20) |  | YES |
| visit_id | varchar(20) | MUL | YES |
| source_visit_id | varchar(20) |  | YES |
| ward_id | varchar(10) |  | YES |
| admitted_at | datetime |  | YES |
| discharged_at | datetime |  | YES |
| discharge_status | varchar(20) |  | YES |
| chronology_valid | tinyint |  | YES |
| updated_at | datetime |  | YES |
| source_file | varchar(120) |  | YES |
| run_id | varchar(40) |  | YES |
| row_hash | char(32) |  | YES |

## bill
Grain: one bill (one per visit)

| column | type | key | nullable |
|---|---|---|---|
| bill_key | int | PRI | NO |
| bill_id | varchar(20) | UNI | NO |
| visit_id | varchar(20) | UNI | NO |
| bill_date | date | MUL | YES |
| consultation_charge | decimal(12,2) |  | YES |
| lab_charge | decimal(12,2) |  | YES |
| pharmacy_charge | decimal(12,2) |  | YES |
| discount | decimal(12,2) |  | YES |
| net_amount | decimal(12,2) |  | NO |
| bill_status | varchar(20) |  | YES |
| updated_at | datetime |  | YES |
| source_file | varchar(120) |  | YES |
| run_id | varchar(40) |  | YES |
| row_hash | char(32) |  | YES |

## payment
Grain: one payment attempt

| column | type | key | nullable |
|---|---|---|---|
| payment_key | int | PRI | NO |
| payment_id | varchar(20) | UNI | NO |
| bill_id | varchar(20) | MUL | YES |
| source_bill_id | varchar(20) |  | YES |
| payment_datetime | datetime |  | YES |
| amount | decimal(12,2) |  | NO |
| payment_mode | varchar(10) |  | YES |
| payment_status | varchar(20) |  | YES |
| transaction_reference | varchar(40) | UNI | NO |
| updated_at | datetime |  | YES |
| source_file | varchar(120) |  | YES |
| run_id | varchar(40) |  | YES |
| row_hash | char(32) |  | YES |

## stg_raw
Grain: one latest raw record per source key

| column | type | key | nullable |
|---|---|---|---|
| source_name | varchar(30) | PRI | NO |
| business_key | varchar(80) | PRI | NO |
| updated_at | varchar(30) |  | YES |
| row_json | text |  | NO |

## etl_run
Grain: one source in one run

| column | type | key | nullable |
|---|---|---|---|
| run_id | varchar(40) | PRI | NO |
| source_name | varchar(30) | PRI | NO |
| batch_id | varchar(40) |  | YES |
| load_mode | varchar(15) |  | YES |
| start_time | datetime |  | YES |
| end_time | datetime |  | YES |
| status | varchar(20) |  | YES |
| rows_read | int |  | YES |
| inserted | int |  | YES |
| updated | int |  | YES |
| rejected | int |  | YES |
| file_hash | char(64) |  | YES |
| error_summary | varchar(500) |  | YES |

## etl_watermark
Grain: one source

| column | type | key | nullable |
|---|---|---|---|
| source_name | varchar(30) | PRI | NO |
| watermark | varchar(30) |  | NO |

## dq_exception
Grain: one record and reason code

| column | type | key | nullable |
|---|---|---|---|
| exception_id | bigint | PRI | NO |
| source_name | varchar(30) | MUL | YES |
| business_key | varchar(80) |  | YES |
| reason_code | varchar(50) | MUL | YES |
| severity | varchar(10) |  | YES |
| disposition | varchar(15) |  | YES |
| detail | varchar(200) |  | YES |
| source_file | varchar(120) |  | YES |
| run_id | varchar(40) |  | YES |

## dq_scorecard
Grain: one source in one run

| column | type | key | nullable |
|---|---|---|---|
| run_id | varchar(40) | PRI | NO |
| source_name | varchar(30) | PRI | NO |
| total | int |  | YES |
| accepted | int |  | YES |
| rejected | int |  | YES |
| duplicate_rows | int |  | YES |
| unresolved | int |  | YES |
| late_arriving | int |  | YES |

## publish_log
Grain: one publication decision per run

| column | type | key | nullable |
|---|---|---|---|
| run_id | varchar(40) | PRI | NO |
| published_at | datetime |  | YES |
| status | varchar(20) |  | YES |
| detail | varchar(500) |  | YES |

## mart_department_daily
Grain: one department per day

| column | type | key | nullable |
|---|---|---|---|
| activity_date | date |  | YES |
| department_id | varchar(10) |  | YES |
| appointments | decimal(41,0) |  | YES |
| cancelled | decimal(41,0) |  | YES |
| no_show | decimal(41,0) |  | YES |
| visits | decimal(41,0) |  | YES |
| avg_wait_min | decimal(44,1) |  | YES |
| avg_consult_min | decimal(44,1) |  | YES |
| billed_net | decimal(34,2) |  | YES |
| collected | decimal(56,2) |  | YES |

## mart_kpi
Grain: one KPI

| column | type | key | nullable |
|---|---|---|---|
| sort_order | int |  | YES |
| kpi_name | varchar(60) |  | YES |
| kpi_value | decimal(18,2) |  | YES |
| unit | varchar(10) |  | YES |