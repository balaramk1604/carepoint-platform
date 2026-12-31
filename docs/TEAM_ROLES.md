# Team roles and GitHub steps (4 members)

| Member | Role | Files to push | Explain in viva |
|---|---|---|---|
| 1 | Data profiling, cleaning, identity | src/__init__.py, src/generate_data.py, src/extract.py, src/transform.py, docs/profiling_report.md, docs/source_to_target.md | dirty data, matching rules, quarantine |
| 2 | MySQL warehouse | sql/01_schema.sql, sql/02_views.sql, src/db.py, src/load.py, docs/ERD.md, docs/ERD.png, docs/data_dictionary.md | keys, grain, upsert, SCD2, indexes |
| 3 | ETL pipeline and control | config/config.yaml, config/local.yaml.example, src/config.py, src/pipeline.py, src/quality.py, run.py, requirements.txt, .gitignore | watermark, transactions, run control, quality gate |
| 4 | Analytics, dashboard, testing | sql/03_analytics.sql, sql/04_marts.sql, src/reports.py, src/dashboard.py, src/incidents.py, tests/, pytest.ini, README.md, docs/incidents.md, docs/design_notes.md, docs/TEAM_ROLES.md, docs/SCREENSHOTS.md | SQL, reconciliation, incidents, tests |

## Member 1 (team lead) does this first
1. On github.com create an EMPTY repository named carepoint-platform (no README).
2. Settings > Collaborators: invite members 2, 3, 4. They accept the invite.
3. In a new empty folder:
```
git init
git config user.name "Your Name"
git config user.email "your-github-email"
```
4. Copy ONLY your files into it (keep the same folder structure), then:
```
git add .
git commit -m "Data generation, extraction, cleaning and patient identity"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/carepoint-platform.git
git push -u origin main
```

## Members 2, 3, 4 (one after another)
```
git clone https://github.com/YOUR_USERNAME/carepoint-platform.git
cd carepoint-platform
git config user.name "Your Name"
git config user.email "your-github-email"
git checkout -b member2-warehouse
```
Copy your files into the folder, then:
```
git add .
git commit -m "MySQL schema, views and idempotent loader"
git push -u origin member2-warehouse
```
On GitHub open a Pull Request and merge it. Branch and message for the others:
- Member 3: member3-etl, "ETL pipeline, run control and quality gate"
- Member 4: member4-analytics, "SQL analytics, dashboard, incidents and tests"

Never push config/local.yaml (it has your password). After all merges everyone runs `git checkout main` and `git pull`.
