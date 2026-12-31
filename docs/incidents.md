# Incident cards (evidence is saved in outputs/evidence/)

| Card | Command | Diagnosis | Resolution |
|---|---|---|---|
| Identity collision | incident identity | ER reuses HIS patient IDs | key is source_system + ID; not merged; flagged ID_COLLISION |
| Late lab result | incident late_lab | results arrive after daily load | watermark picks them up; 25 rows updated |
| Duplicate payment file | incident duplicate_payment | same export delivered twice | SHA-256 file hash skips it; totals unchanged |
| Prescription mismatch | incident prescription_mismatch | missing Rx / wrong medicine | 10 rows quarantined with reason codes |
| Partial ETL failure | etl --fail-at bill, then etl | billing fails midway | rollback; restart skips loaded sources |
| Billing correction | incident billing_correction | bill revised after payment | upsert by bill_id; balances recalculated |
| Invalid chronology | incident chronology | end before start | flagged, excluded from time KPIs |
| Quality gate | incident bad_batch | 40% negative amounts | batch BLOCKED; corrected rerun loads once |
