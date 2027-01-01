# SPDX-License-Identifier: Apache-2.0
"""Portable static benchmark report."""
from html import escape
import json

REPO = "https://github.com/xli431/egooddball-benchmark"
STYLE = """body{font:16px/1.55 system-ui,sans-serif;background:#f3f6f8;color:#152d40;margin:0 auto;padding:3vw;max-width:1000px}
header,section{padding:clamp(16px,3vw,38px);background:white;border-radius:15px;margin:16px 0}
header{background:#102e42;color:white}header a{color:#92e3d5}b{color:#8ce7d4;letter-spacing:.09em;font-size:13px}
h1{font-size:clamp(26px,4vw,45px);line-height:1.12;margin:.5em 0}h2{margin-top:0;overflow-wrap:anywhere}h3{margin-top:2em}
div{overflow:auto}table{width:100%;border-collapse:collapse;text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
td,th{padding:10px;border-bottom:1px solid #dee6ea}th{font-size:14px;background:#edf4f5}td:first-child,th:first-child{text-align:left}
svg{min-width:660px;max-width:100%;display:block}a{color:#006961}small{color:#4a606f}"""


def num(v):
    return "—" if v is None else f"{v:.3f}"


def bounds(m, k):
    v = m.get(k + "_ci95")
    return num(m[k]) + (f" [{num(v[0])}, {num(v[1])}]" if v else "")


def chart(methods):
    h = 62 + 52 * len(methods)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {h}" role="img" aria-label="Rank by balanced accuracy and by paired difference from clock" font-family="system-ui,sans-serif" font-size="16" fill="#152d40">',
        '<text x="10" y="24" font-weight="bold">Full rollout · bAcc</text><text x="890" y="24" text-anchor="end" font-weight="bold">bAcc minus matched clock</text>',
    ]
    left = sorted(methods, key=lambda k: (methods[k]["rank"], k))
    right = sorted(methods, key=lambda k: (methods[k]["delta_rank"], k))
    for i, k in enumerate(left):
        m = methods[k]
        y = 60 + i * 52
        z = 60 + right.index(k) * 52
        color = ["#00796d", "#b64a21", "#475bc1", "#79487a"][i % 4]
        parts.append(
            f'<path d="M350 {y} C440 {y} 460 {z} 550 {z}" fill="none" stroke="{color}" stroke-width="4"/>'
        )
        for x, a, t, v, r in [
            (10, "start", y, "bacc", "rank"),
            (890, "end", z, "delta", "delta_rank"),
        ]:
            label = f"#{m[r]:g}  {escape(k)}  {m[v]:+.3f}"
            fit = (
                'textLength="330" lengthAdjust="spacingAndGlyphs"'
                if len(label) > 34 or not k.isascii()
                else ""
            )
            parts.append(
                f'<text x="{x}" y="{t+5}" text-anchor="{a}" fill="{color}" {fit}>{label}</text>'
            )
    return "".join(parts) + "</svg>"


def table(head, rows):
    return (
        "<div><table><tr>"
        + "".join(f"<th>{h}</th>" for h in head)
        + "</tr>"
        + "".join(
            "<tr>" + "".join(f"<td>{escape(str(x))}</td>" for x in row) + "</tr>"
            for row in rows
        )
        + "</table></div>"
    )


def render(stage, data):
    (stage / "benchmark.json").write_text(
        json.dumps(data, sort_keys=True, ensure_ascii=False, allow_nan=False, indent=2)
        + "\n",
        encoding="utf8",
    )
    tag = "SYNTHETIC EXAMPLE" if data["synthetic"] else "LOCAL REPLAY"
    html = [
        f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>EgoOddball | Monitor comparison</title><style>{STYLE}</style>
<header><b>EGOODDBALL &nbsp; / &nbsp; {tag} &nbsp; / &nbsp; v{data['version']}</b>
<h1>Does the ranking survive a clock baseline?</h1>
<p>Each monitor competes against elapsed time under its own alarm rule. Compare the original ranking with the margin over that clock.</p>
<a href="https://xli431.github.io/egooddball-benchmark/verified.html">Verified leaderboard</a> · <a href="benchmark.json">Results &amp; settings</a> · <a href="{REPO}">Reproduce the demo</a> · <a href="{REPO}/blob/main/docs/posteval.md">After lerobot-eval</a> · <a href="{REPO}/blob/main/docs/benchmark.md">Methods</a> · <a href="https://arxiv.org/abs/2611.38981">Paper</a></header>"""
    ]
    if data["synthetic"]:
        html.append(
            "<strong>Illustrative scores only. These rankings describe fictional monitors.</strong>"
        )
    for i, (task, t) in enumerate(sorted(data["tasks"].items())):
        cell = t["full"]
        html.append(
            f'<section><h2>{escape(task)}</h2><p>{cell["success"]} successes · {cell["failure"]} failures · Length ceiling {num(t["ceiling"])}</p>'
        )
        if "methods" in cell:
            svg = chart(cell["methods"])
            file = "ranking.svg" if not i else f"ranking-{i+1}.svg"
            (stage / file).write_text(svg, encoding="utf8")
            html.append(
                f'<div>{svg}</div><a href="{file}">Save chart</a> · Ties share midranks and appear alphabetically. Kendall τ-b {num(cell["tau_b"])}'
            )
            html.append(
                table(
                    [
                        "Monitor",
                        "bAcc",
                        "Clock",
                        "Δ [95%]",
                        "Rank [95%]",
                        "Δ rank [95%]",
                        "Δ leader share",
                    ],
                    [
                        [
                            k,
                            num(m["bacc"]),
                            num(m["clock"]),
                            bounds(m, "delta"),
                            bounds(m, "rank"),
                            bounds(m, "delta_rank"),
                            num(m.get("delta_rank_top_share")),
                        ]
                        for k, m in cell["methods"].items()
                    ],
                )
            )
        else:
            html.append(cell["reason"])
        html.append("<h3>A2 · Compare episodes still running</h3>")
        for f, c in t["landmarks"].items():
            html.append(
                f'<p>{float(f):.1%} · step {c["step"]} · {c["success"]} successes and {c["failure"]} failures</p>'
            )
            html.append(
                c.get("reason")
                or table(
                    ["Monitor", "bAcc", "Clock", "Δ [95%]"],
                    [
                        [k, num(m["bacc"]), num(m["clock"]), bounds(m, "delta")]
                        for k, m in c["methods"].items()
                    ],
                )
            )
        html.append("<h3>A3 · Select on one half, score on the other</h3>")
        rows = []
        for k, p in t["profiles"].items():
            a = p["a3"]
            rows.append(
                [
                    k,
                    a.get("reason") or " / ".join(r["selected"] for r in a["folds"]),
                    *[num(a.get(n)) for n in ("reused_twa", "held_twa", "sensitivity")],
                ]
            )
        html.append(
            table(
                [
                    "Monitor",
                    "Selected for folds 0 / 1",
                    "Reused TWA",
                    "Held-out TWA",
                    "Change",
                ],
                rows,
            )
            + "</section>"
        )
    html.append(
        f"""<section><h2>Reading the comparison</h2>Seed {data['seed']} · {data['draws']} paired bootstrap draws requested. Intervals condition on calibration and primary settings. Leader shares split ties. Dashes indicate unavailable values.
<p>Clock margins describe sensitivity to elapsed time. Visual reliance, lead time before failure and intervention utility each require additional evidence.</p></section></html>"""
    )
    (stage / "index.html").write_text("".join(html), encoding="utf8")
