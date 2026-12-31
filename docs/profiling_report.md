# Source profiling report

| source | rows | columns | duplicate_rows | distinct_keys | odd_dates | status_variants | invalid_status | missing_fk | negative_values |
|---|---|---|---|---|---|---|---|---|---|
| department | 10 | 5 | 0 | 10 | 0 | 0 | 0 | 0 | 0 |
| doctor | 45 | 4 | 0 | 45 | 0 | 0 | 0 | 0 | 0 |
| patient | 5182 | 9 | 30 | 5152 | 0 | 0 | 0 | 0 | 0 |
| appointment | 8280 | 8 | 80 | 8200 | 698 | 9 | 0 | 89 | 0 |
| visit | 6522 | 10 | 0 | 6522 | 512 | 4 | 0 | 25 | 0 |
| lab_order | 3612 | 8 | 0 | 3612 | 0 | 3 | 0 | 33 | 0 |
| prescription | 4725 | 7 | 0 | 4725 | 0 | 1 | 0 | 0 | 35 |
| pharmacy_dispensing | 4304 | 7 | 0 | 4304 | 0 | 1 | 0 | 0 | 0 |
| bill | 6236 | 10 | 0 | 6236 | 0 | 1 | 0 | 0 | 0 |
| payment | 5899 | 8 | 40 | 5859 | 0 | 2 | 0 | 40 | 1 |
| admission | 1098 | 9 | 0 | 1098 | 0 | 2 | 0 | 0 | 0 |

## department
Grain: one row per department. Business key: department_id.

| column | data type | null % |
|---|---|---|
| department_id | text | 0.0 |
| department_name | text | 0.0 |
| department_type | text | 0.0 |
| active_flag | text | 0.0 |
| updated_at | text | 0.0 |

## doctor
Grain: one row per doctor. Business key: doctor_id.

| column | data type | null % |
|---|---|---|
| doctor_id | text | 0.0 |
| doctor_name_token | text | 0.0 |
| department_id | text | 0.0 |
| updated_at | text | 0.0 |

## patient
Grain: one row per patient per source system. Business key: source_system, patient_id.

| column | data type | null % |
|---|---|---|
| patient_id | text | 0.0 |
| source_system | text | 0.0 |
| name_token | text | 0.0 |
| dob | datetime | 0.0 |
| gender_code | text | 0.0 |
| phone_token | text | 0.0 |
| city | text | 3.13 |
| registration_date | datetime | 0.0 |
| updated_at | text | 0.0 |

## appointment
Grain: one row per booking. Business key: appointment_id.

| column | data type | null % |
|---|---|---|
| appointment_id | text | 0.0 |
| patient_id | text | 0.0 |
| department_id | text | 0.0 |
| doctor_id | text | 0.0 |
| appointment_datetime | datetime | 0.0 |
| status | text | 0.0 |
| source_system | text | 0.0 |
| updated_at | text | 0.0 |

## visit
Grain: one row per hospital visit. Business key: visit_id.

| column | data type | null % |
|---|---|---|
| visit_id | text | 0.0 |
| appointment_id | text | 9.18 |
| patient_id | text | 0.0 |
| source_system | text | 0.0 |
| department_id | text | 0.0 |
| checkin_time | datetime | 0.0 |
| consultation_start | datetime | 0.0 |
| consultation_end | datetime | 0.0 |
| visit_status | text | 0.0 |
| updated_at | text | 0.0 |

## lab_order
Grain: one row per test ordered. Business key: lab_order_id.

| column | data type | null % |
|---|---|---|
| lab_order_id | text | 0.0 |
| visit_id | text | 0.0 |
| test_code | text | 0.0 |
| ordered_at | datetime | 0.0 |
| sample_collected_at | datetime | 0.0 |
| result_ready_at | datetime | 5.54 |
| lab_status | text | 0.0 |
| updated_at | text | 0.0 |

## prescription
Grain: one row per medicine prescribed. Business key: prescription_id.

| column | data type | null % |
|---|---|---|
| prescription_id | text | 0.0 |
| visit_id | text | 0.0 |
| medicine_code | text | 0.0 |
| prescribed_quantity | numeric | 0.0 |
| prescribed_at | datetime | 0.0 |
| prescription_status | text | 0.0 |
| updated_at | text | 0.0 |

## pharmacy_dispensing
Grain: one row per dispensing event. Business key: dispense_id.

| column | data type | null % |
|---|---|---|
| dispense_id | text | 0.0 |
| prescription_id | text | 0.0 |
| medicine_code | text | 0.0 |
| dispensed_quantity | numeric | 0.0 |
| dispensed_at | datetime | 0.0 |
| dispense_status | text | 0.0 |
| updated_at | text | 0.0 |

## bill
Grain: one row per bill. Business key: bill_id.

| column | data type | null % |
|---|---|---|
| bill_id | text | 0.0 |
| visit_id | text | 0.0 |
| bill_date | datetime | 0.0 |
| consultation_charge | numeric | 0.0 |
| lab_charge | numeric | 0.0 |
| pharmacy_charge | numeric | 0.0 |
| discount | numeric | 0.0 |
| net_amount | numeric | 0.0 |
| bill_status | text | 0.0 |
| updated_at | text | 0.0 |

## payment
Grain: one row per payment attempt. Business key: payment_id.

| column | data type | null % |
|---|---|---|
| payment_id | text | 0.02 |
| bill_id | text | 0.0 |
| payment_datetime | datetime | 0.0 |
| amount | numeric | 0.0 |
| payment_mode | text | 0.0 |
| payment_status | text | 0.0 |
| transaction_reference | text | 0.0 |
| updated_at | text | 0.0 |

## admission
Grain: one row per inpatient stay. Business key: admission_id.

| column | data type | null % |
|---|---|---|
| admission_id | text | 0.0 |
| patient_id | text | 0.0 |
| visit_id | text | 0.0 |
| source_system | text | 0.0 |
| ward_id | text | 0.0 |
| admitted_at | datetime | 0.0 |
| discharged_at | datetime | 8.93 |
| discharge_status | numeric | 0.0 |
| updated_at | text | 0.0 |
