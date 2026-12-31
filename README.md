# CarePoint Healthcare Operations Data Platform
Python, Pandas, SQL and MySQL. Synthetic data only.

## Setup (Windows, VS Code)
1. Install Python 3.10+, MySQL Server 8 (remember the root password) and VS Code.
2. Unzip, then in VS Code: File > Open Folder > carepoint_platform. Open Terminal > New Terminal.
3. Run:
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```
If activation is blocked: `Set-ExecutionPolicy -Scope Process Bypass`, then activate again.
4. Copy config/local.yaml.example to config/local.yaml and put your MySQL password in it.
5. Follow docs/SCREENSHOTS.md. To start over at any time: `python run.py init`.

Folders: config, src (ETL), sql (schema, views, queries, marts), tests, docs. data/ and outputs/ are created when you run.
