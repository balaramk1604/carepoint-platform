-- Trusted management tables. Built as *_new and swapped in only when quality checks pass.
DROP TABLE IF EXISTS mart_department_daily_new;
CREATE TABLE mart_department_daily_new AS
SELECT activity_date, department_id,
       SUM(appointments) AS appointments, SUM(cancelled) AS cancelled, SUM(no_show) AS no_show,
       SUM(visits) AS visits, ROUND(SUM(wait_sum)/NULLIF(SUM(timed),0),1) AS avg_wait_min,
       ROUND(SUM(consult_sum)/NULLIF(SUM(timed),0),1) AS avg_consult_min,
       SUM(billed) AS billed_net, SUM(collected) AS collected
FROM (
  SELECT DATE(appointment_datetime) AS activity_date, department_id, 1 AS appointments,
         (status='CANCELLED') AS cancelled, (status='NO_SHOW') AS no_show,
         0 AS visits, 0 AS wait_sum, 0 AS consult_sum, 0 AS timed, 0 AS billed, 0 AS collected
  FROM appointment
  UNION ALL
  SELECT DATE(checkin_time), department_id, 0, 0, 0, 1,
         IF(chronology_valid=1, TIMESTAMPDIFF(MINUTE, checkin_time, consultation_start), 0),
         IF(chronology_valid=1, TIMESTAMPDIFF(MINUTE, consultation_start, consultation_end), 0),
         IF(chronology_valid=1, 1, 0), 0, 0
  FROM visit
  UNION ALL
  SELECT b.bill_date, v.department_id, 0, 0, 0, 0, 0, 0, 0, b.net_amount, b.paid_amount
  FROM v_bill_reconciliation b JOIN visit v ON v.visit_id = b.visit_id
) x
WHERE activity_date IS NOT NULL
GROUP BY activity_date, department_id;

DROP TABLE IF EXISTS mart_kpi_new;
CREATE TABLE mart_kpi_new (sort_order INT, kpi_name VARCHAR(60), kpi_value DECIMAL(18,2), unit VARCHAR(10));
INSERT INTO mart_kpi_new SELECT 1, 'Appointments', COUNT(*), '' FROM appointment;
INSERT INTO mart_kpi_new SELECT 2, 'Completed visits', COUNT(*), '' FROM visit WHERE visit_status='COMPLETED';
INSERT INTO mart_kpi_new SELECT 3, 'No-show and cancellation rate', 100*AVG(status IN ('NO_SHOW','CANCELLED')), '%' FROM appointment;
INSERT INTO mart_kpi_new SELECT 4, 'Average waiting time', AVG(TIMESTAMPDIFF(MINUTE, checkin_time, consultation_start)), 'min' FROM visit WHERE chronology_valid=1;
INSERT INTO mart_kpi_new SELECT 5, 'Pending lab results', COUNT(*), '' FROM lab_order WHERE lab_status='PENDING';
INSERT INTO mart_kpi_new SELECT 6, 'Payment collection rate', 100*SUM(LEAST(paid_amount, net_amount))/NULLIF(SUM(net_amount),0), '%' FROM v_bill_reconciliation;
INSERT INTO mart_kpi_new SELECT 7, 'Average inpatient stay', AVG(TIMESTAMPDIFF(HOUR, admitted_at, discharged_at))/24, 'days' FROM admission WHERE chronology_valid=1 AND discharged_at IS NOT NULL;
INSERT INTO mart_kpi_new SELECT 8, 'Patients who revisited', COUNT(*), '' FROM (SELECT patient_key FROM visit WHERE patient_key IS NOT NULL GROUP BY patient_key HAVING COUNT(*)>1) r;
