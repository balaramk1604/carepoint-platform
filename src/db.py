"""Small MySQL helpers used by every module."""
import re
import mysql.connector
import pandas as pd
from .config import CFG, ROOT


def connect(use_db=True):
    params = dict(CFG["mysql"])
    if not use_db:
        params.pop("database")
    return mysql.connector.connect(autocommit=False, **params)


def query(conn, sql, params=None):
    """Run a SELECT and return a DataFrame."""
    cur = conn.cursor()
    cur.execute(sql, params or ())
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    cur.close()
    return pd.DataFrame(rows, columns=cols)


def execute(conn, sql, params=None):
    cur = conn.cursor()
    cur.execute(sql, params or ())
    cur.close()


def executemany(conn, sql, rows):
    if not rows:
        return
    cur = conn.cursor()
    for i in range(0, len(rows), 1000):
        cur.executemany(sql, rows[i:i + 1000])
    cur.close()


def run_sql_file(conn, name):
    text = (ROOT / "sql" / name).read_text(encoding="utf-8")
    text = re.sub(r"--[^\n]*", "", text)
    for stmt in [s.strip() for s in text.split(";") if s.strip()]:
        execute(conn, stmt)
    conn.commit()


def init_database():
    """Drop and recreate the warehouse (demo reset)."""
    name = CFG["mysql"]["database"]
    conn = connect(use_db=False)
    execute(conn, f"DROP DATABASE IF EXISTS `{name}`")
    execute(conn, f"CREATE DATABASE `{name}` CHARACTER SET utf8mb4")
    conn.commit()
    conn.close()
    conn = connect()
    run_sql_file(conn, "01_schema.sql")
    run_sql_file(conn, "02_views.sql")
    conn.close()
