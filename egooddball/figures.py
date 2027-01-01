# SPDX-License-Identifier: Apache-2.0
"""Offline vector figures for the common reference pipeline."""
from html import escape


def svg(title, subtitle, height, rows):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 {height}" '
        f'width="720" height="{height}" role="img"><title>{escape(title)}</title>'
        f'<rect width="720" height="{height}" fill="white"/>'
        '<g font-family="Arial, sans-serif" font-size="15" fill="#132d43">'
        f'<text x="12" y="24" font-size="18" font-weight="bold">{escape(title)}</text>'
        f'<text x="12" y="48">{escape(subtitle)}</text>'
        + "".join(rows) + "</g></svg>\n"
    )


def label(x, y, value, anchor="start"):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}">{escape(str(value))}</text>'


def short(name):
    return name if len(name) <= 22 else name[:20] + "…"


def ranks(metrics):
    return {k: 1 + sum(v["bacc"] > m["bacc"] + 1e-12 for v in metrics.values())
            for k, m in metrics.items()}


def plot_rank(title, full, cell):
    left, right = full["metrics"], cell["metrics"]
    a, b = ranks(left), ranks(right)
    order = sorted(left, key=lambda k: (a[k], b[k], k))
    final = sorted(order, key=b.get)
    rows = [label(12, 78, "Method"), label(275, 78, "Full bAcc", "middle"),
            label(601, 78, f"Before step {cell['step']}", "middle")]
    for i, k in enumerate(order):
        y, z = 105 + 30*i, 105 + 30*final.index(k)
        color = "#ad5800" if k == "clock" else "#00685e"
        dash = ' stroke-dasharray="6 3"' if k == "clock" else ""
        rows.extend([label(12, y+5, short(k)), label(327, y+5, f"#{a[k]}   {left[k]['bacc']:.3f}", "end"),
                     f'<path d="M340 {y} L535 {z}" stroke="{color}" stroke-width="2.5"{dash}/>',
                     label(548, z+5, f"#{b[k]}   {right[k]['bacc']:.3f}")])
    return svg(title, f"Full n={full['success']+full['failure']}   →   "
               f"Landmark n={cell['success']+cell['failure']}     •     Ties share rank",
               100+30*len(order), rows)


def plot_margin(title, full):
    rows = [label(12, 78, "Method"), label(580, 78, "Δ bAcc [95% CI]", "middle")]
    values = [(k, m) for k, m in full["metrics"].items() if k != "clock"]
    height = 128 + 32*len(values)
    for v in (-1, 0, 1):
        x = 350 + 110*v
        color = "#586d7b" if not v else "#ccd7dd"
        rows.extend([label(x, height-10, v, "middle"),
                     f'<path d="M{x} 82 V{height-31}" stroke="{color}"/>'])
    for i, (name, m) in enumerate(values):
        y, ci, d = 102+32*i, m["ci95"], m["delta_bacc"]
        rows.append(label(12, y+5, short(name)))
        if ci:
            rows.append(f'<path d="M{350+110*ci[0]} {y} H{350+110*ci[1]}" stroke="#007567" stroke-width="3"/>')
        rows.append(f'<circle cx="{350+110*d}" cy="{y}" r="5" fill="#07384c"/>')
        rows.append(label(475, y+5, f"{d:+.3f}  " + (f"[{ci[0]:+.3f}, {ci[1]:+.3f}]" if ci else "CI unavailable")))
    return svg(title, "Full bAcc minus clock   •   Paired episode bootstrap, fixed calibration", height, rows)


def figures(out, index, task, result, synthetic):
    if len(result.get("full", {}).get("metrics", {})) < 2:
        return ""
    title = ("Synthetic · " if synthetic else "") + f"Task {index} · {short(task)}"
    full = result["full"]
    files = [("margin", plot_margin(title, full))]
    for cell in result["landmarks"].values():
        if cell["metrics"]:
            files.append((f"rank-L{cell['step']}", plot_rank(title, full, cell)))
    links = []
    for name, xml in files:
        filename = f"task-{index}-{name}.svg"
        (out / filename).write_text(xml, encoding="utf-8")
        links.append(f'<figure><img style="width:100%;max-width:720px" alt="{name}" src="{filename}">'
                     f'<figcaption><a download href="{filename}">Download {name} SVG</a></figcaption></figure>')
    return "".join(links)
