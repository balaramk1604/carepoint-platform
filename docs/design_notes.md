# Design notes
Flow: CSV -> extract -> watermark/file hash -> landing (stg_raw) -> transform -> quality gate -> upsert per table (one transaction each) -> post-load checks -> mart swap -> SQL and dashboard.

- Idempotency: business-key upsert, row hash, file hash, unique constraints.
- Incremental: every source uses the updated_at watermark in etl_watermark.
- Recovery: `etl --batch NAME --full` replays a batch; etl_run keeps the audit trail. Older versions never overwrite newer ones.
- Extensions done: SCD2, lineage, index performance, automated tests, controlled recovery.
- Not done: CDC DELETE events, PySpark.
- Limitations: a row already in the warehouse is not deleted if a later version is quarantined. Landing data is re-transformed in memory each run, fine at this size; for 100x scale, transform only affected keys, bulk load with LOAD DATA and partition facts by month.
- Privacy: all data is synthetic; dashboard and journey view show no names, phones or DOB.
