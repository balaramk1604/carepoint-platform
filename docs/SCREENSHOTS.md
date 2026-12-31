# Commands and screenshots (run in this order in the VS Code terminal)

| # | Command | Capture |
|---|---|---|
| 1 | python run.py check ; python run.py init | connection OK, database created |
| 2 | python run.py generate | row counts of 11 source files |
| 3 | python run.py profile | profiling table |
| 4 | python run.py etl --fail-at bill | billing FAILED, rolled back, marts not published |
| 5 | python run.py etl | SKIPPED for loaded sources, bill/payment/admission SUCCESS |
| 6 | python run.py etl | nothing new to load |
| 7 | python run.py etl --full | inserted=0 updated=0 |
| 8 | python run.py status | run control, scorecard, exceptions, counts |
| 9 | python run.py incident identity | collision evidence |
| 10 | python run.py incident late_lab | before/after |
| 11 | python run.py incident duplicate_payment | totals unchanged |
| 12 | python run.py incident prescription_mismatch | quarantine counts |
| 13 | python run.py incident billing_correction | before/after balances |
| 14 | python run.py incident chronology | flagged visits, KPI unchanged |
| 15 | python run.py incident bad_batch | BLOCKED, then fixed |
| 16 | python run.py incident scd | two department versions |
| 17 | python run.py queries Q01 ... Q13 (one at a time) | each SQL result |
| 18 | python run.py exceptions | files created; open quarantine.csv |
| 19 | python run.py lineage | KPI to file and run ID |
| 20 | python run.py perf | with and without index |
| 21 | python -m pytest -v | 4 passed |
| 22 | python run.py dashboard, then open outputs/dashboard.html in a browser | tiles, charts, scorecard |
| 23 | open docs/ERD.png | ER diagram |
| 24 | MySQL Workbench: SHOW TABLES; in carepoint_dw | tables |
| 25 | GitHub: commits page and merged pull requests | each member's contribution |
