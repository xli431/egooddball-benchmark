# SPDX-License-Identifier: Apache-2.0
"""Self-contained report. Escape untrusted labels for each output format."""
from html import escape as esc
import json
from .figures import figures


def fmt(x):
    return "—" if x is None else f"{x:.3f}"


def tex(s):
    return "".join(
        {
            "\\": r"\textbackslash{}",
            "~": r"\textasciitilde{}",
            "^": r"\textasciicircum{}",
        }.get(c, "\\" + c if c in "#$%&_{}" else c)
        for c in s
    )


STYLE = """
*{box-sizing:border-box}body{margin:auto;padding:4vw;max-width:1080px;background:#f5f7f8;color:#152e41;font:16px/1.5 system-ui}
header,section{padding:24px;background:white;margin:18px 0;border:1px solid #d7e2e6;border-radius:12px;overflow:auto}
header{background:#122e41;color:white}h1,h2,p{margin:6px 0}small{letter-spacing:.08em;font-weight:700}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;text-align:right;font-size:14px}
th,td{padding:9px;border-bottom:1px solid #dde6ea;white-space:nowrap}th:first-child,td:first-child{text-align:left}
th{color:#456073}b{color:#006c68}strong{color:#995114}em{font-style:normal;color:#865311}
i{display:inline-block;background:#008882;height:8px;margin-right:8px}h3{margin-bottom:3px}
@media print{header{color:black}body{padding:0}section{overflow:visible}tr,h3{break-inside:avoid}}
"""


def write_report(out, data):
    (out / "audit_summary.json").write_text(
        json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf8",
    )
    label = "SYNTHETIC DEMO" if data["synthetic"] else "USER DATA"
    html = [
        f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>EgoOddball audit</title><style>{STYLE}</style><header><small>{label} / EGOODDBALL {data["version"]}</small><h1>How much can waiting earn?</h1><p>Offline evaluation · failure = 1 · higher scores indicate higher risk</p></header>'
    ]
    if "evaluation" in data:
        m = data["evaluation"]
        html.append(
            f'<p>LeRobot evaluation · {m["episodes"]} episodes · measured decision counts</p>'
        )
        if "horizon" in m:
            html.append(
                f'<p>Latent MSE · {m["dimension"]} dimensions · {m["horizon"]} steps ahead. Alarms use score arrival. Outcome discrimination alone cannot establish warning before onset.</p>'
            )
    if "lerobot" in data:
        meta = data["lerobot"]
        html.append(
            f'<p>LeRobot {meta["version"]} · {meta["episodes"]} episodes across all splits · {meta["fps"]} FPS · lengths in recorded frames</p>'
        )
    html.append('<p><a href="paper_table.tex" download>LaTeX table</a> · <a href="audit_summary.json" download>Results JSON</a> · <a href="https://xli431.github.io/egooddball-benchmark/verified.html" rel="noreferrer">Independent review guide and leaderboard ↗</a></p>')
    table = [
        f"% {label} / EgoOddball. S/F = successes/failures. Descriptive estimates.",
        r"\begin{tabular}{llrlrrrr}",
        r"Task & Window & S/F & Method & bAcc & TWA & $\Delta$ & 95\% CI \\ \hline",
    ]
    for index, (task, r) in enumerate(data["tasks"].items(), 1):
        html.append(
            f'<section><small>TEST · {r["n_test"]} EPISODES · MAX LENGTH {r["horizon"]}</small><h2>{esc(task)}</h2>'
        )
        html.append(
            f'<p>Length-only bAcc ceiling <b>{fmt(r["ceiling"])}</b> · best fixed alarm step in hindsight</p>'
        )
        html.append(
            "<table><tr><th>Outcome</th><th>Episodes</th><th>Mean steps</th><th>At max length</th></tr>"
        )
        for k, m in r["lengths"].items():
            html.append(
                f'<tr><td>{k}</td><td>{m["count"]}</td><td>{fmt(m["mean"])}</td><td>{m["at_max"]}</td></tr>'
            )
        html.append("</table>")
        if r["ceiling"] is None:
            html.append("<p>One outcome class is absent. Balanced accuracy cannot be estimated.</p>")
        elif r["ceiling"] > .5:
            html.append("<p>Duration can separate outcomes here. Compare a matched clock and inspect earlier decision windows before attributing the score to sensor evidence.</p>")
        else:
            html.append("<p>Waiting alone offers no gain above 0.500 under this one-sided length rule.</p>")
        if "full" not in r:
            table.append(
                f'{tex(task)} & Full & {r["lengths"]["success"]["count"]}/{r["lengths"]["failure"]["count"]} & Ceiling & {fmt(r["ceiling"])} & -- & -- & -- '
                + r"\\"
            )
            html.append(
                "<p>Metadata only. Monitor comparison requires decision records.</p></section>"
            )
            continue
        if "clock_alarm_step" in r:
            html.append(
                f'<p>Fixed clock grid · stride {data["clock_stride"]} · threshold {fmt(r["thresholds"]["clock"])} · first possible alarm at step {r["clock_alarm_step"]}</p>'
            )
        choice = esc(r["dev_choice"]) if r["dev_choice"] else "No selection"
        html.append(
            f'<p>CAL successes {r["n_cal_success"]} · DEV choice <b>{choice}</b> · late TEST scores excluded {r["late_test_rows"]}</p>'
        )
        if r["n_cal_success"] < 20:
            html.append(
                "<p><em>Small calibration sample. Inspect thresholds before interpreting results.</em></p>"
            )
        for key, cell in [("Full", r["full"]), *r["landmarks"].items()]:
            name = key if key == "Full" else f'{float(key):.1%} · step {cell["step"]}'
            support = f'{cell["success"]}/{cell["failure"]}'
            html.append(
                f'<h3>{name}</h3><p>{support} successes/failures · {cell["no_score_yet"]} without an available score</p>'
            )
            window = "Full" if key == "Full" else f'L={cell["step"]}'
            if not cell["metrics"]:
                html.append(f'<strong>Not estimable · {cell["reason"]}</strong>')
                table.append(
                    f"{tex(task)} & {window} & {support} & N/A & -- & -- & -- & -- " + r"\\"
                )
                continue
            html.append(
                "<table><tr><th>Stream</th><th>bAcc</th><th>Δ vs clock</th><th>Paired 95% CI</th><th>TWA</th></tr>"
            )
            for k, m in cell["metrics"].items():
                ci = "—" if not m["ci95"] else " to ".join(map(fmt, m["ci95"]))
                color = "#b75a17" if k == "clock" else "#008882"
                html.append(
                    f'<tr><td>{esc(k)}</td><td><i style="background:{color};width:{100*m["bacc"]:.1f}px"></i>{fmt(m["bacc"])}</td><td>{fmt(m["delta_bacc"])}</td><td>{ci}</td><td>{fmt(m.get("twa"))}</td></tr>'
                )
                table.append(
                    f'{tex(task)} & {window} & {support} & {tex(k)} & {fmt(m["bacc"])} & {fmt(m.get("twa"))} & {fmt(m["delta_bacc"])} & {ci} '
                    + r"\\"
                )
            html.append("</table>")
            for a, b in cell.get("reversals", []):
                html.append(
                    f"<p><strong>Order reversed vs full bAcc</strong> · {esc(a)} / {esc(b)}. Check survivor counts before interpreting this shift.</p>"
                )
        html.append(figures(out, index, task, r, data["synthetic"]))
        html.append("</section>")
    table.append(r"\end{tabular}")
    (out / "paper_table.tex").write_text(
        ("\n".join(table) + "\n").replace("—", "--"), encoding="utf8"
    )
    html.append(
        f'<footer><b>Reading the audit</b><p>{data["pipeline"]} · {data["quantile_method"]} CAL quantile {data["quantile"]}, strict threshold. For score logs, the clock shares the monitor grid. Landmarks require five episodes per outcome and use arrivals strictly before L.</p><p>Paired episode bootstrap within each outcome ({data["draws"]} draws, seed {data["seed"]}). Intervals condition on fitted thresholds and DEV choices. Dashes indicate unavailable or inapplicable metrics. Comparisons are descriptive.</p><p>Outcome prediction alone cannot establish visual reliance, warning before onset or benefits of intervention.</p><small>INPUT SHA256</small><br><code>{data["sha256"]}</code></footer></html>'
    )
    (out / "audit_report.html").write_text("\n".join(html), encoding="utf8")
