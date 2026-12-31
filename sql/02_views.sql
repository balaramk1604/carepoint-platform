CREATE OR REPLACE VIEW v_dispense_reconciliation AS
SELECT p.prescription_id, p.visit_id, p.medicine_code, p.prescribed_quantity,
       COALESCE(SUM(d.dispensed_quantity),0) AS dispensed_quantity,
       CASE WHEN SUM(d.dispensed_quantity) IS NULL THEN 'NOT_DISPENSED'
            WHEN SUM(d.dispensed_quantity) < p.prescribed_quantity THEN 'PARTIAL'
            WHEN SUM(d.dispensed_quantity) > p.prescribed_quantity THEN 'EXCESS'
            ELSE 'MATCHED' END AS dispense_result
FROM prescription p
LEFT JOIN pharmacy_dispensing d ON d.prescription_id = p.prescription_id
WHERE p.prescription_status <> 'CANCELLED'
GROUP BY p.prescription_id, p.visit_id, p.medicine_code, p.prescribed_quantity;

CREATE OR REPLACE VIEW v_bill_reconciliation AS
SELECT b.bill_id, b.visit_id, b.bill_date, b.net_amount,
       COALESCE(x.paid,0) AS paid_amount,
       b.net_amount - COALESCE(x.paid,0) AS balance,
       CASE WHEN COALESCE(x.paid,0) = 0 AND b.net_amount > 0 THEN 'UNPAID'
            WHEN x.paid < b.net_amount THEN 'PARTIALLY_PAID'
            WHEN x.paid > b.net_amount THEN 'OVERPAID'
            ELSE 'FULLY_PAID' END AS recon_status
FROM bill b
LEFT JOIN (SELECT bill_id, SUM(amount) AS paid FROM payment
           WHERE payment_status = 'SUCCESS' AND bill_id IS NOT NULL GROUP BY bill_id) x
       ON x.bill_id = b.bill_id
WHERE b.bill_status <> 'CANCELLED';

-- One row per visit, plus one row per appointment that never became a visit.
-- Only synthetic keys and operational fields (no names, phones or DOB).
CREATE OR REPLACE VIEW v_patient_journey AS
SELECT p.patient_key, p.registration_date, a.appointment_id, a.appointment_datetime, a.status AS appointment_status,
       v.visit_id, v.department_id, v.checkin_time, v.consultation_start, v.consultation_end,
       (SELECT COUNT(*) FROM lab_order l WHERE l.visit_id = v.visit_id) AS lab_orders,
       (SELECT COUNT(*) FROM prescription r WHERE r.visit_id = v.visit_id) AS prescriptions,
       (SELECT COUNT(*) FROM prescription r JOIN pharmacy_dispensing d ON d.prescription_id = r.prescription_id
         WHERE r.visit_id = v.visit_id) AS dispensings,
       b.bill_id, b.net_amount, b.paid_amount, b.recon_status,
       ad.admission_id, ad.admitted_at, ad.discharged_at,
       CASE WHEN a.appointment_id IS NULL THEN 'VISIT_WITHOUT_APPOINTMENT' ELSE 'LINKED' END AS journey_flag
FROM visit v
LEFT JOIN patient p ON p.patient_key = v.patient_key
LEFT JOIN appointment a ON a.appointment_id = v.appointment_id
LEFT JOIN v_bill_reconciliation b ON b.visit_id = v.visit_id
LEFT JOIN admission ad ON ad.visit_id = v.visit_id
UNION ALL
SELECT p.patient_key, p.registration_date, a.appointment_id, a.appointment_datetime, a.status,
       NULL, a.department_id, NULL, NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, NULL, NULL, NULL,
       'APPOINTMENT_WITHOUT_VISIT'
FROM appointment a
LEFT JOIN patient p ON p.patient_key = a.patient_key
WHERE NOT EXISTS (SELECT 1 FROM visit v WHERE v.appointment_id = a.appointment_id);
