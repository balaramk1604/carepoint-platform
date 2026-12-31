-- ===== Dimensions =====
CREATE TABLE department (
  department_key INT AUTO_INCREMENT PRIMARY KEY,
  department_id VARCHAR(10) NOT NULL UNIQUE,
  department_name VARCHAR(80) NOT NULL,
  department_type VARCHAR(20),
  active_flag CHAR(1) NOT NULL,
  updated_at DATETIME,
  source_file VARCHAR(120), run_id VARCHAR(40), row_hash CHAR(32));

CREATE TABLE department_history (
  history_key INT AUTO_INCREMENT PRIMARY KEY,
  department_id VARCHAR(10) NOT NULL,
  department_name VARCHAR(80), department_type VARCHAR(20), active_flag CHAR(1),
  effective_from DATETIME NOT NULL, effective_to DATETIME NULL,
  current_flag TINYINT NOT NULL,
  INDEX ix_dh (department_id, current_flag));

CREATE TABLE doctor (
  doctor_key INT AUTO_INCREMENT PRIMARY KEY,
  doctor_id VARCHAR(10) NOT NULL UNIQUE,
  doctor_name_token VARCHAR(30),
  department_id VARCHAR(10) NOT NULL,
  updated_at DATETIME,
  source_file VARCHAR(120), run_id VARCHAR(40), row_hash CHAR(32),
  FOREIGN KEY (department_id) REFERENCES department(department_id));

CREATE TABLE patient (
  patient_key INT AUTO_INCREMENT PRIMARY KEY,
  patient_code VARCHAR(40) NOT NULL UNIQUE,
  name_token VARCHAR(30), dob DATE, gender_code CHAR(1), phone_token VARCHAR(30),
  city VARCHAR(40), registration_date DATE, updated_at DATETIME,
  source_file VARCHAR(120), run_id VARCHAR(40), row_hash CHAR(32));

CREATE TABLE patient_xref (
  xref_key INT AUTO_INCREMENT PRIMARY KEY,
  source_system VARCHAR(20) NOT NULL,
  patient_id VARCHAR(30) NOT NULL,
  patient_key INT NOT NULL,
  match_rule VARCHAR(30), match_status VARCHAR(20),
  source_file VARCHAR(120), run_id VARCHAR(40), row_hash CHAR(32),
  UNIQUE KEY uq_xref (source_system, patient_id),
  FOREIGN KEY (patient_key) REFERENCES patient(patient_key));

-- ===== Operational facts =====
CREATE TABLE appointment (
  appointment_key INT AUTO_INCREMENT PRIMARY KEY,
  appointment_id VARCHAR(20) NOT NULL UNIQUE,
  patient_key INT NULL, patient_id VARCHAR(30), source_system VARCHAR(20),
  department_id VARCHAR(10) NULL, source_department_id VARCHAR(20),
  doctor_id VARCHAR(10) NULL, source_doctor_id VARCHAR(20),
  appointment_datetime DATETIME, status VARCHAR(20), updated_at DATETIME,
  source_file VARCHAR(120), run_id VARCHAR(40), row_hash CHAR(32),
  FOREIGN KEY (patient_key) REFERENCES patient(patient_key),
  FOREIGN KEY (department_id) REFERENCES department(department_id),
  FOREIGN KEY (doctor_id) REFERENCES doctor(doctor_id),
  INDEX ix_appt_date (appointment_datetime, department_id));

CREATE TABLE visit (
  visit_key INT AUTO_INCREMENT PRIMARY KEY,
  visit_id VARCHAR(20) NOT NULL UNIQUE,
  appointment_id VARCHAR(20) NULL, source_appointment_id VARCHAR(20),
  patient_key INT NULL, patient_id VARCHAR(30), source_system VARCHAR(20),
  department_id VARCHAR(10) NULL, source_department_id VARCHAR(20),
  checkin_time DATETIME, consultation_start DATETIME, consultation_end DATETIME,
  visit_status VARCHAR(20), chronology_valid TINYINT, updated_at DATETIME,
  source_file VARCHAR(120), run_id VARCHAR(40), row_hash CHAR(32),
  FOREIGN KEY (appointment_id) REFERENCES appointment(appointment_id),
  FOREIGN KEY (patient_key) REFERENCES patient(patient_key),
  FOREIGN KEY (department_id) REFERENCES department(department_id),
  INDEX ix_visit_time (checkin_time, department_id));

CREATE TABLE lab_order (
  lab_order_key INT AUTO_INCREMENT PRIMARY KEY,
  lab_order_id VARCHAR(20) NOT NULL UNIQUE,
  visit_id VARCHAR(20) NULL, source_visit_id VARCHAR(20),
  test_code VARCHAR(20), ordered_at DATETIME, sample_collected_at DATETIME,
  result_ready_at DATETIME, lab_status VARCHAR(20), chronology_valid TINYINT, updated_at DATETIME,
  source_file VARCHAR(120), run_id VARCHAR(40), row_hash CHAR(32),
  FOREIGN KEY (visit_id) REFERENCES visit(visit_id),
  INDEX ix_lab_status (lab_status, ordered_at));

CREATE TABLE prescription (
  prescription_key INT AUTO_INCREMENT PRIMARY KEY,
  prescription_id VARCHAR(20) NOT NULL UNIQUE,
  visit_id VARCHAR(20) NOT NULL, medicine_code VARCHAR(20) NOT NULL,
  prescribed_quantity DECIMAL(10,2) NOT NULL, prescribed_at DATETIME,
  prescription_status VARCHAR(20), updated_at DATETIME,
  source_file VARCHAR(120), run_id VARCHAR(40), row_hash CHAR(32),
  FOREIGN KEY (visit_id) REFERENCES visit(visit_id));

CREATE TABLE pharmacy_dispensing (
  dispensing_key INT AUTO_INCREMENT PRIMARY KEY,
  dispense_id VARCHAR(20) NOT NULL UNIQUE,
  prescription_id VARCHAR(20) NOT NULL, medicine_code VARCHAR(20) NOT NULL,
  dispensed_quantity DECIMAL(10,2) NOT NULL, dispensed_at DATETIME,
  dispense_status VARCHAR(20), updated_at DATETIME,
  source_file VARCHAR(120), run_id VARCHAR(40), row_hash CHAR(32),
  FOREIGN KEY (prescription_id) REFERENCES prescription(prescription_id));

CREATE TABLE bill (
  bill_key INT AUTO_INCREMENT PRIMARY KEY,
  bill_id VARCHAR(20) NOT NULL UNIQUE,
  visit_id VARCHAR(20) NOT NULL UNIQUE, bill_date DATE,
  consultation_charge DECIMAL(12,2), lab_charge DECIMAL(12,2), pharmacy_charge DECIMAL(12,2),
  discount DECIMAL(12,2), net_amount DECIMAL(12,2) NOT NULL,
  bill_status VARCHAR(20), updated_at DATETIME,
  source_file VARCHAR(120), run_id VARCHAR(40), row_hash CHAR(32),
  FOREIGN KEY (visit_id) REFERENCES visit(visit_id),
  INDEX ix_bill_date (bill_date));

CREATE TABLE payment (
  payment_key INT AUTO_INCREMENT PRIMARY KEY,
  payment_id VARCHAR(20) NOT NULL UNIQUE,
  bill_id VARCHAR(20) NULL, source_bill_id VARCHAR(20),
  payment_datetime DATETIME, amount DECIMAL(12,2) NOT NULL CHECK (amount >= 0),
  payment_mode VARCHAR(10), payment_status VARCHAR(20),
  transaction_reference VARCHAR(40) NOT NULL UNIQUE, updated_at DATETIME,
  source_file VARCHAR(120), run_id VARCHAR(40), row_hash CHAR(32),
  FOREIGN KEY (bill_id) REFERENCES bill(bill_id));

CREATE TABLE admission (
  admission_key INT AUTO_INCREMENT PRIMARY KEY,
  admission_id VARCHAR(20) NOT NULL UNIQUE,
  patient_key INT NULL, patient_id VARCHAR(30), source_system VARCHAR(20),
  visit_id VARCHAR(20) NULL, source_visit_id VARCHAR(20), ward_id VARCHAR(10),
  admitted_at DATETIME, discharged_at DATETIME, discharge_status VARCHAR(20),
  chronology_valid TINYINT, updated_at DATETIME,
  source_file VARCHAR(120), run_id VARCHAR(40), row_hash CHAR(32),
  FOREIGN KEY (patient_key) REFERENCES patient(patient_key),
  FOREIGN KEY (visit_id) REFERENCES visit(visit_id));

-- ===== Control, audit and quality =====
CREATE TABLE stg_raw (
  source_name VARCHAR(30) NOT NULL, business_key VARCHAR(80) NOT NULL,
  updated_at VARCHAR(30), row_json TEXT NOT NULL,
  PRIMARY KEY (source_name, business_key));

CREATE TABLE etl_run (
  run_id VARCHAR(40) NOT NULL, source_name VARCHAR(30) NOT NULL,
  batch_id VARCHAR(40), load_mode VARCHAR(15),
  start_time DATETIME, end_time DATETIME, status VARCHAR(20),
  rows_read INT DEFAULT 0, inserted INT DEFAULT 0, updated INT DEFAULT 0, rejected INT DEFAULT 0,
  file_hash CHAR(64), error_summary VARCHAR(500),
  PRIMARY KEY (run_id, source_name));

CREATE TABLE etl_watermark (
  source_name VARCHAR(30) PRIMARY KEY, watermark VARCHAR(30) NOT NULL);

CREATE TABLE dq_exception (
  exception_id BIGINT AUTO_INCREMENT PRIMARY KEY,
  source_name VARCHAR(30), business_key VARCHAR(80), reason_code VARCHAR(50),
  severity VARCHAR(10), disposition VARCHAR(15), detail VARCHAR(200),
  source_file VARCHAR(120), run_id VARCHAR(40),
  UNIQUE KEY uq_exc (source_name, business_key, reason_code),
  INDEX ix_exc_reason (reason_code));

CREATE TABLE dq_scorecard (
  run_id VARCHAR(40), source_name VARCHAR(30),
  total INT, accepted INT, rejected INT, duplicate_rows INT, unresolved INT, late_arriving INT,
  PRIMARY KEY (run_id, source_name));

CREATE TABLE publish_log (
  run_id VARCHAR(40) PRIMARY KEY, published_at DATETIME, status VARCHAR(20), detail VARCHAR(500));
