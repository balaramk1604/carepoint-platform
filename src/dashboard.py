"""Builds outputs/dashboard.html. Every number comes from SQL."""
import base64
import html
import io
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .config import OUT
from .db import connect, query

INK, TEAL, AMBER, RED = "#14323a", "#0f7c80", "#c98a10", "#b23a48"


def chart(draw, title):
    fig, ax = plt.subplots(figsize=(6.4, 3.2), dpi=110)
    draw(ax)
    ax.set_title(title, loc="left", color=INK, fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    buf = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buf, format="png")
    plt.close(fig)
    return f'<img alt="{title}" src="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}">'


def lines(df, series, title):
    def draw(ax):
        for col, label, color in series:
            ax.plot(df["week"], df[col].astype(float), label=label, color=color, lw=2)
        ax.set_ylim(bottom=0)
        ax.legend(frameon=False, fontsize=8)
        ax.tick_params(axis="x", labelrotation=45, labelsize=7)
    return chart(draw, title)


def bars(labels, values, title, color=TEAL):
    def draw(ax):
        ax.barh(list(labels), [float(v or 0) for v in values], color=color)
        ax.invert_yaxis()
        ax.tick_params(labelsize=8)
    return chart(draw, title)


def table(df):
    return df.to_html(index=False, border=0, na_rep="-")


def build():
    conn = connect()
    kpis = query(conn, "SELECT kpi_name, kpi_value, unit FROM mart_kpi ORDER BY sort_order")
    weekly = query(conn, """SELECT DATE_SUB(activity_date, INTERVAL WEEKDAY(activity_date) DAY) AS week,
        SUM(appointments) AS appointments, SUM(visits) AS visits, SUM(billed_net) AS billed, SUM(collected) AS collected
        FROM mart_department_daily WHERE activity_date BETWEEN '2026-10-05' AND '2026-12-27' GROUP BY week ORDER BY week""")
    dept = query(conn, """SELECT d.department_name AS department, SUM(m.appointments) AS appointments, SUM(m.visits) AS visits,
        ROUND(AVG(m.avg_wait_min),1) AS avg_wait_min, SUM(m.billed_net) AS net_revenue,
        ROUND(100*SUM(m.collected)/NULLIF(SUM(m.billed_net),0),1) AS collected_pct
        FROM mart_department_daily m JOIN department d ON d.department_id=m.department_id
        GROUP BY d.department_name ORDER BY d.department_name""")
    recon = query(conn, "SELECT recon_status, COUNT(*) AS bills FROM v_bill_reconciliation GROUP BY recon_status")
    run = query(conn, "SELECT MAX(end_time) AS t FROM etl_run WHERE status='SUCCESS'").iat[0, 0]
    fresh = query(conn, "SELECT MAX(updated_at) AS t FROM visit").iat[0, 0]
    publish = query(conn, "SELECT status, detail FROM publish_log ORDER BY published_at DESC, run_id DESC LIMIT 1").iloc[0]
    dq = query(conn, """SELECT source_name, total, accepted, rejected, duplicate_rows, unresolved, late_arriving
        FROM dq_scorecard s WHERE run_id=(SELECT MAX(run_id) FROM dq_scorecard x WHERE x.source_name=s.source_name)
        ORDER BY source_name""")
    conn.close()

    tiles = ""
    for r in kpis.itertuples():
        v = float(r.kpi_value or 0)
        text = f"{v:,.0f}" if r.unit == "" else f"{v:,.1f} {r.unit}"
        tiles += f'<div class="tile"><b>{text}</b><span>{html.escape(r.kpi_name)}</span></div>'
    charts = [lines(weekly, [("appointments", "Appointments", TEAL), ("visits", "Visits", AMBER)], "Weekly appointments and visits"),
              lines(weekly, [("billed", "Billed", INK), ("collected", "Collected", TEAL)], "Weekly billed and collected"),
              bars(dept["department"], dept["net_revenue"], "Net revenue by department"),
              bars(dept["department"], dept["avg_wait_min"], "Average waiting time (minutes)", AMBER),
              bars(recon["recon_status"], recon["bills"], "Bill reconciliation status", RED)]
    state = "ok" if publish["status"] == "PUBLISHED" else "bad"
    page = f"""<!doctype html><html><head><meta charset="utf-8"><title>CarePoint Operations</title><style>
body{{font-family:'Segoe UI',system-ui,sans-serif;margin:0;background:#eef3f2;color:{INK}}}
header{{background:{INK};color:#fff;padding:20px 32px}} h1{{margin:0 0 6px;font-size:24px}}
.ok{{color:#8fe0b0}} .bad{{color:#ffb0b0}} main{{padding:24px 32px;max-width:1300px}}
.tiles{{display:grid;grid-template-columns:repeat(4,1fr);gap:2px;background:#c5d5d3}}
.tile{{background:#fff;padding:18px}} .tile b{{display:block;font-size:28px;color:{TEAL}}}
.charts{{display:grid;grid-template-columns:repeat(2,1fr);gap:16px;margin-top:20px}} img{{width:100%;background:#fff}}
table{{border-collapse:collapse;width:100%;background:#fff;font-size:13px}}
td,th{{padding:6px 10px;border-bottom:1px solid #dde7e6;text-align:right}} td:first-child,th:first-child{{text-align:left}}
</style></head><body><header><h1>CarePoint Hospital Operations</h1>
<div>Data as of {fresh} | Last successful ETL: {run} | Data quality: <b class="{state}">{publish['status']}</b> ({html.escape(str(publish['detail']))})</div>
<div>Synthetic data only</div></header><main><div class="tiles">{tiles}</div><div class="charts">{''.join(charts)}</div>
<h2>Department comparison</h2>{table(dept)}<h2>Data quality scorecard (latest load per source)</h2>{table(dq)}
<h2>Where the numbers come from</h2><p>Tiles: table mart_kpi, SQL in sql/04_marts.sql (from appointment, visit, lab_order,
bill, payment, admission). Trends and department table: mart_department_daily. Reconciliation: view v_bill_reconciliation.</p>
</main></body></html>"""
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "dashboard.html"
    path.write_text(page, encoding="utf-8")
    print(f"Dashboard written to {path}")
    return path
