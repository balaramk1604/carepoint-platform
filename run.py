"""Command line entry point:  python run.py <command>"""
import argparse
import sys


def main():
    ap = argparse.ArgumentParser(description="CarePoint Healthcare Data Platform")
    ap.add_argument("command", choices=["check", "init", "generate", "profile", "etl", "status", "queries",
                                        "incident", "exceptions", "dashboard", "lineage", "perf"])
    ap.add_argument("name", nargs="?", help="incident name, or query code such as Q09")
    ap.add_argument("--batch", help="batch folder")
    ap.add_argument("--full", action="store_true", help="ignore watermark and file hash")
    ap.add_argument("--fail-at", help="simulate a failure while loading this source")
    a = ap.parse_args()

    from src import db, reports
    from src.config import CFG
    a.batch = a.batch or CFG['load']['batch_id']
    if a.command == "check":
        conn = db.connect(use_db=False)
        print("MySQL connection OK. Server version:", db.query(conn, "SELECT VERSION() AS v").iat[0, 0])
    elif a.command == "init":
        db.init_database()
        print("Database created: tables and views are ready.")
    elif a.command == "generate":
        from src.generate_data import generate
        generate()
    elif a.command == "profile":
        reports.profile(a.batch)
    elif a.command == "etl":
        from src.pipeline import run_etl
        sys.exit(0 if run_etl(a.batch, a.full, a.fail_at) in ("SUCCESS", "SKIPPED") else 1)
    elif a.command == "status":
        reports.status()
    elif a.command == "queries":
        reports.run_queries(a.name)
    elif a.command == "incident":
        from src import incidents
        incidents.run(a.name)
    elif a.command == "exceptions":
        reports.export_exceptions()
    elif a.command == "dashboard":
        from src import dashboard
        dashboard.build()
    elif a.command == "lineage":
        reports.lineage()
    elif a.command == "perf":
        reports.performance()


if __name__ == "__main__":
    main()
