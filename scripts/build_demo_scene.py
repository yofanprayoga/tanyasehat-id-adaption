#!/usr/bin/env python3
"""Draw the glass towers on demo/index.html from the real row counts.

Reads datasets/original_dataset.jsonl (seed) and datasets/improved_dataset_v3.jsonl (v3),
counts rows per category and draws two isometric glass towers on a gridded glass plinth:
one tower per dataset, one floor per category, red-flag as the crown. Both towers share one
scale, so a floor is as tall as its row count. Each v3 floor gets a label with a leader line.
The scene goes between the <!-- scene:start --> / <!-- scene:end --> markers; the same
outlines, enlarged, go between <!-- bg:start --> / <!-- bg:end --> as the backdrop.

Usage: python scripts/build_demo_scene.py
"""
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "demo" / "index.html"

# bottom -> top; red-flag is the crown so its colour reads first
ORDER = [
    ("common", "Keluhan umum"),
    ("referral", "Rujukan"),
    ("education", "Edukasi"),
    ("wellness", "Hidup sehat"),
    ("red_flag", "Red-flag"),
]
TONE = {"common": "t1", "referral": "t2", "education": "t3", "wellness": "t4", "red_flag": "rf"}
W = D = 84           # footprint of a tower, in plan units
V3_HEIGHT = 220      # height of the v3 tower; the seed tower uses the same scale
GAP = 120            # offset of the v3 tower along +x and -y
MARGIN = 16          # plinth beyond the towers
PLINTH_T = 12        # plinth thickness
GRID = 32            # plinth grid step
LABEL_GAP = 32       # minimum distance between two floor labels
COS30 = 0.8660254


def count(path):
    rows = [json.loads(line) for line in path.open(encoding="utf-8") if line.strip()]
    return Counter(r.get("category") for r in rows), len(rows)


def P(x, y, z):
    return ((x - y) * COS30, (x + y) * 0.5 - z)


def pts(*ps):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in ps)


def idn(n):
    return f"{n:,}".replace(",", ".")


def tower(ox, oy, counts, k, name):
    """One tower: faint back edges, then one <g> per floor, bottom to top."""
    top = sum(counts[c] for c, _ in ORDER) * k
    back = (f'<polyline class="lo" points="{pts(P(ox, oy + D, 0), P(ox, oy, 0), P(ox + W, oy, 0))}"/>'
            f'<polyline class="lo" points="{pts(P(ox, oy, 0), P(ox, oy, top))}"/>')
    out, floors, z = [f'<g class="back">{back}</g>'], [], 0.0
    for i, (cat, _) in enumerate(ORDER):
        z0, z1 = z, z + counts[cat] * k
        crown = i == len(ORDER) - 1
        g = [
            f'<polygon class="fl" points="{pts(P(ox, oy + D, z0), P(ox + W, oy + D, z0), P(ox + W, oy + D, z1), P(ox, oy + D, z1))}"/>',
            f'<polygon class="fr" points="{pts(P(ox + W, oy, z0), P(ox + W, oy + D, z0), P(ox + W, oy + D, z1), P(ox + W, oy, z1))}"/>',
        ]
        if crown:
            roof = pts(P(ox, oy, z1), P(ox + W, oy, z1), P(ox + W, oy + D, z1), P(ox, oy + D, z1))
            g.append(f'<polygon class="ft" points="{roof}"/>')
            g.append(f'<polygon class="sheen" points="{roof}"/>')
            g.append(f'<polygon class="ln" points="{roof}"/>')
        g.append(f'<polyline class="ln" points="{pts(P(ox, oy + D, z1), P(ox + W, oy + D, z1), P(ox + W, oy, z1))}"/>')
        g.append(f'<polyline class="ln" points="{pts(P(ox, oy + D, z0), P(ox, oy + D, z1))}"/>')
        g.append(f'<polyline class="ln" points="{pts(P(ox + W, oy + D, z0), P(ox + W, oy + D, z1))}"/>')
        g.append(f'<polyline class="ln" points="{pts(P(ox + W, oy, z0), P(ox + W, oy, z1))}"/>')
        out.append(f'<g class="sl {TONE[cat]}" data-cat="{cat}">' + "".join(g) + "</g>")
        floors.append((cat, (z0 + z1) / 2))
        z = z1
    return f'<g class="tower {name}">' + "".join(out) + "</g>", top, floors


def spread(ys, gap):
    """Push label positions apart so neighbours are at least `gap` apart, keeping order."""
    ys = list(ys)
    for _ in range(50):
        moved = False
        for i in range(1, len(ys)):
            short = gap - (ys[i] - ys[i - 1])
            if short > 0.01:
                ys[i - 1] -= short / 2
                ys[i] += short / 2
                moved = True
        if not moved:
            break
    return ys


def main():
    seed, n_seed = count(ROOT / "datasets" / "original_dataset.jsonl")
    v3, n_v3 = count(ROOT / "datasets" / "improved_dataset_v3.jsonl")
    k = V3_HEIGHT / n_v3
    towers = [(0, 0, seed, "seed"), (GAP, -GAP, v3, "v3")]

    # plinth: glass slab with a plan grid, laminated sides
    x0, x1 = -MARGIN, GAP + W + MARGIN
    y0, y1 = -GAP - MARGIN, D + MARGIN
    corners = [P(x0, y0, 0), P(x1, y0, 0), P(x1, y1, 0), P(x0, y1, 0)]
    grid = []
    for gx in range(x0 + GRID, x1, GRID):
        grid.append(f"M{pts(P(gx, y0, 0))}L{pts(P(gx, y1, 0))}")
    for gy in range(y0 + GRID, y1, GRID):
        grid.append(f"M{pts(P(x0, gy, 0))}L{pts(P(x1, gy, 0))}")
    plinth = [
        f'<polygon class="pl" points="{pts(P(x0, y1, 0), P(x1, y1, 0), P(x1, y1, -PLINTH_T), P(x0, y1, -PLINTH_T))}"/>',
        f'<polygon class="pr" points="{pts(P(x1, y0, 0), P(x1, y1, 0), P(x1, y1, -PLINTH_T), P(x1, y0, -PLINTH_T))}"/>',
        f'<polygon class="pt" points="{pts(*corners)}"/>',
        f'<path class="mesh" d="{"".join(grid)}"/>',
    ]
    for zl in (-3, -6, -9):
        plinth.append(f'<polyline class="lam" points="{pts(P(x0, y1, zl), P(x1, y1, zl), P(x1, y0, zl))}"/>')
    plinth.append(f'<polygon class="ln" points="{pts(*corners)}"/>')
    plinth.append(f'<polyline class="ln" points="{pts(P(x0, y1, 0), P(x0, y1, -PLINTH_T), P(x1, y1, -PLINTH_T), P(x1, y0, -PLINTH_T), P(x1, y0, 0))}"/>')
    plinth.append(f'<polyline class="ln" points="{pts(P(x1, y1, 0), P(x1, y1, -PLINTH_T))}"/>')

    # contact shadow under each tower, a little toward the back
    shade = []
    for ox, oy, _, _ in towers:
        e = 5
        shade.append(f'<polygon points="{pts(P(ox - e, oy - e - 6, 0), P(ox + W + e, oy - e - 6, 0), P(ox + W + e, oy + D + e - 6, 0), P(ox - e, oy + D + e - 6, 0))}"/>')

    parts, tops, floors = [], {}, {}
    for ox, oy, c, name in towers:
        svg, top, fl = tower(ox, oy, c, k, name)
        parts.append(svg)
        tops[name] = (ox, oy, top)
        floors[name] = fl

    # view box: plinth plus the v3 roof, with a margin
    xs = [p[0] for p in corners]
    vb_x0, vb_x1 = min(xs) - 8, max(xs) + 8
    vb_y0 = P(GAP, -GAP, tops["v3"][2])[1] - 8
    vb_y1 = P(x1, y1, -PLINTH_T)[1] + 8
    vw, vh = vb_x1 - vb_x0, vb_y1 - vb_y0
    pct = lambda x, y: (100 * (x - vb_x0) / vw, 100 * (y - vb_y0) / vh)

    # labels for the v3 floors, top floor first, with elbow leaders to the right edge of the box
    ox, oy, _ = tops["v3"]
    xr = P(ox + W, oy, 0)[0]                       # right edge of the v3 tower on screen
    v3_floors = list(reversed(floors["v3"]))        # top to bottom
    ys = [P(ox + W, oy, zm)[1] for _, zm in v3_floors]
    lys = spread(ys, LABEL_GAP)
    names = dict(ORDER)
    leads, labels = [], []
    for (cat, zm), y, ly in zip(v3_floors, ys, lys):
        tone = TONE[cat]
        leads.append(f'<polyline class="lead {tone}" data-cat="{cat}" pathLength="1" '
                     f'points="{pts((xr + 3, y), (xr + 10, y), (vb_x1 - 12, ly), (vb_x1 - 2, ly))}"/>')
        _, top_pct = pct(0, ly)
        labels.append(f'<span class="lbl {tone}" data-cat="{cat}" style="top:{top_pct:.2f}%">'
                      f'<span>{names[cat]}</span><b data-count="{v3[cat]}">{idn(v3[cat])}</b></span>')

    caps = []
    for (ox_, oy_, c, name), label, n in zip(towers, ("Seed", "v3"), (n_seed, n_v3)):
        lx, _ = pct(P(ox_ + W / 2, oy_ + D / 2, 0)[0], 0)   # under the centre of the tower
        caps.append(f'<span class="cap" style="left:{lx:.2f}%">{label} · <b data-count="{n}">{idn(n)}</b> baris</span>')

    legend = []
    for cat, name in reversed(ORDER):
        num = f"<b>{idn(v3[cat])}</b>" if cat == "red_flag" else idn(v3[cat])
        legend.append(
            f'<li class="{TONE[cat]}" data-cat="{cat}" tabindex="0"><span class="sw"></span><span>{name}</span>'
            f'<span class="n">{seed[cat]} <i>→</i> {num}</span></li>'
        )
    legend.append(f'<li class="total"><span></span><span>Total</span><span class="n">{n_seed} <i>→</i> {idn(n_v3)}</span></li>')

    label = (f"Dua menara kaca. Seed {n_seed} baris dan v3 {idn(n_v3)} baris, satu lantai per kategori: "
             + ", ".join(f"{name} {seed[c]} jadi {idn(v3[c])}" for c, name in reversed(ORDER)) + ".")
    defs = ('<defs><filter id="soft" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="7"/></filter>'
            '<linearGradient id="sheen" x1="0" y1="0" x2="1" y2="1"><stop class="s0" offset="0"/><stop class="s1" offset=".55"/>'
            '</linearGradient></defs>')
    scene = (
        f'<div class="scene"><div class="tilt"><div class="draw">'
        f'<svg viewBox="{vb_x0:.1f} {vb_y0:.1f} {vw:.1f} {vh:.1f}" role="img" aria-label="{label}">{defs}'
        f'<g class="floor">{"".join(plinth)}</g>'
        f'<g class="shade" filter="url(#soft)">{"".join(shade)}</g>'
        f'{"".join(parts)}<g class="leads">{"".join(leads)}</g></svg>'
        f'{"".join(labels)}{"".join(caps)}</div></div></div>'
        f'<ul class="legend">{"".join(legend)}</ul>'
    )

    sil = [f"M{pts(*corners).replace(' ', ' L')}Z"]
    for ox_, oy_, top in tops.values():
        ring = [P(ox_, oy_ + D, 0), P(ox_ + W, oy_ + D, 0), P(ox_ + W, oy_, 0), P(ox_ + W, oy_, top), P(ox_, oy_, top), P(ox_, oy_ + D, top)]
        sil.append(f"M{pts(*ring).replace(' ', ' L')}Z")
        sil.append(f"M{pts(P(ox_, oy_ + D, top), P(ox_ + W, oy_ + D, top), P(ox_ + W, oy_, top)).replace(' ', ' L')}")
    bg = (f'<div class="bg" aria-hidden="true"><svg viewBox="{vb_x0:.1f} {vb_y0:.1f} {vw:.1f} {vh:.1f}" preserveAspectRatio="xMidYMid meet">'
          f'<path d="{" ".join(sil)}"/></svg></div>')

    html = PAGE.read_text(encoding="utf-8")
    html, n1 = re.subn(r"<!-- scene:start -->.*?<!-- scene:end -->", lambda m: f"<!-- scene:start -->{scene}<!-- scene:end -->", html, flags=re.S)
    html, n2 = re.subn(r"<!-- bg:start -->.*?<!-- bg:end -->", lambda m: f"<!-- bg:start -->{bg}<!-- bg:end -->", html, flags=re.S)
    if n1 != 1 or n2 != 1:
        raise SystemExit(f"markers not found (scene {n1}, bg {n2})")
    tmp = PAGE.with_suffix(".html.tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    tmp.replace(PAGE)
    print(f"scene written: seed {n_seed}, v3 {n_v3}, viewBox {vw:.0f}x{vh:.0f}, labels at {', '.join(f'{y:.0f}' for y in lys)}")


if __name__ == "__main__":
    main()
