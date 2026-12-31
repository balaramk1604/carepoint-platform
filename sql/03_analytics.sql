-- name: Q01 Daily appointment volume by department and status
SELECT DATE(appointment_datetime) AS day, department_id, status, COUNT(*) AS appointments
FROM appointment GROUP BY DATE(appointment_datetime), department_id, status ORDER BY day DESC, department_id, status;

-- name: Q02 Appointment to visit conversion rate by department
SELECT a.department_id, COUNT(DISTINCT a.appointment_id) AS appointments, COUNT(DISTINCT v.appointment_id) AS converted,
       ROUND(100*COUNT(DISTINCT v.appointment_id)/COUNT(DISTINCT a.appointment_id),1) AS conversion_pct
FROM appointment a LEFT JOIN visit v ON v.appointment_id = a.appointment_id
GROUP BY a.department_id ORDER BY conversion_pct DESC;

-- name: Q03 Average patient waiting time by department and date
SELECT department_id, DATE(checkin_time) AS day,
       ROUND(AVG(TIMESTAMPDIFF(MINUTE, checkin_time, consultation_start)),1) AS avg_wait_min
FROM visit WHERE chronology_valid = 1 GROUP BY department_id, DATE(checkin_time) ORDER BY day DESC, department_id;

-- name: Q04 Average consultation duration by department
SELECT department_id, ROUND(AVG(TIMESTAMPDIFF(MINUTE, consultation_start, consultation_end)),1) AS avg_consult_min
FROM visit WHERE chronology_valid = 1 GROUP BY department_id ORDER BY department_id;

-- name: Q05 Lab turnaround time by test code and department
SELECT l.test_code, v.department_id, COUNT(*) AS results,
       ROUND(AVG(TIMESTAMPDIFF(MINUTE, l.ordered_at, l.result_ready_at))/60,1) AS avg_tat_hours
FROM lab_order l JOIN visit v ON v.visit_id = l.visit_id
WHERE l.result_ready_at IS NOT NULL AND l.chronology_valid = 1
GROUP BY l.test_code, v.department_id ORDER BY l.test_code, v.department_id;

-- name: Q06 Lab orders pending beyond 48 hours
SELECT lab_order_id, visit_id, test_code, ordered_at,
       TIMESTAMPDIFF(HOUR, ordered_at, (SELECT MAX(updated_at) FROM visit)) AS pending_hours
FROM lab_order WHERE lab_status = 'PENDING'
HAVING pending_hours > 48 ORDER BY pending_hours DESC;

-- name: Q07 Prescribed versus dispensed including partial and excess
SELECT dispense_result, COUNT(*) AS prescriptions, SUM(prescribed_quantity) AS prescribed, SUM(dispensed_quantity) AS dispensed
FROM v_dispense_reconciliation GROUP BY dispense_result
UNION ALL
SELECT reason_code, COUNT(*), NULL, NULL FROM dq_exception
WHERE reason_code IN ('UNMATCHED_PRESCRIPTION','MEDICINE_MISMATCH') GROUP BY reason_code;

-- name: Q08 Daily billing amount, discount and net revenue by department
SELECT b.bill_date, v.department_id, SUM(b.consultation_charge+b.lab_charge+b.pharmacy_charge) AS billed,
       SUM(b.discount) AS discount, SUM(b.net_amount) AS net_revenue
FROM bill b JOIN visit v ON v.visit_id = b.visit_id
GROUP BY b.bill_date, v.department_id ORDER BY b.bill_date DESC, v.department_id;

-- name: Q09 Bill to payment reconciliation
SELECT recon_status, COUNT(*) AS bills, SUM(net_amount) AS billed, SUM(paid_amount) AS paid, SUM(balance) AS balance
FROM v_bill_reconciliation GROUP BY recon_status
UNION ALL
SELECT 'ORPHAN_PAYMENT', COUNT(*), NULL, SUM(amount), NULL FROM payment WHERE bill_id IS NULL AND payment_status='SUCCESS';

-- name: Q10 Inpatient admissions, average length of stay and pending discharge
SELECT COUNT(*) AS admissions,
       ROUND(AVG(CASE WHEN chronology_valid=1 THEN TIMESTAMPDIFF(HOUR, admitted_at, discharged_at) END)/24,2) AS avg_stay_days,
       SUM(discharged_at IS NULL) AS pending_discharge, SUM(chronology_valid=0) AS invalid_order
FROM admission;

-- name: Q11 Patient revisits using canonical patient keys
SELECT patient_key, COUNT(*) AS visits, MIN(checkin_time) AS first_visit, MAX(checkin_time) AS last_visit
FROM visit WHERE patient_key IS NOT NULL GROUP BY patient_key HAVING COUNT(*) > 1 ORDER BY visits DESC, patient_key;

-- name: Q12 Department operational scorecard
SELECT d.department_id, d.department_name,
  (SELECT COUNT(*) FROM appointment a WHERE a.department_id=d.department_id) AS appointments,
  (SELECT COUNT(*) FROM visit v WHERE v.department_id=d.department_id) AS visits,
  (SELECT COUNT(*) FROM lab_order l JOIN visit v ON v.visit_id=l.visit_id WHERE v.department_id=d.department_id) AS lab_orders,
  (SELECT COUNT(*) FROM v_dispense_reconciliation r JOIN visit v ON v.visit_id=r.visit_id
     WHERE v.department_id=d.department_id AND r.dispense_result<>'MATCHED') AS pharmacy_exceptions,
  (SELECT SUM(b.net_amount) FROM bill b JOIN visit v ON v.visit_id=b.visit_id WHERE v.department_id=d.department_id) AS net_revenue
FROM department d ORDER BY d.department_id;

-- name: Q13 Journey linkage exceptions
SELECT 'Appointments without visits' AS check_name, COUNT(*) AS records FROM v_patient_journey WHERE journey_flag='APPOINTMENT_WITHOUT_VISIT'
UNION ALL SELECT 'Visits without appointments', COUNT(*) FROM v_patient_journey WHERE journey_flag='VISIT_WITHOUT_APPOINTMENT'
UNION ALL SELECT 'Lab orders without valid visit', COUNT(*) FROM lab_order WHERE visit_id IS NULL
UNION ALL SELECT 'Prescriptions without dispensing', COUNT(*) FROM v_dispense_reconciliation WHERE dispense_result='NOT_DISPENSED';
