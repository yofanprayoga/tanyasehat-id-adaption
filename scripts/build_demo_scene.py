#!/usr/bin/env python3
"""Draw the glass table on demo/index.html from the real row counts.

Reads datasets/original_dataset.jsonl (seed) and datasets/improved_dataset_v3.jsonl (v3),
counts rows per category, and writes two isometric glass blocks (one per dataset, sliced by
category, red-flag on top) between the <!-- scene:start --> / <!-- scene:end --> markers.
The same outlines, enlarged, go between <!-- bg:start --> / <!-- bg:end --> as the backdrop.

Usage: python scripts/build_demo_scene.py
"""
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "demo" / "index.html"

# bottom -> top; red-flag sits on top so its colour reads first
ORDER = [
    ("common", "Keluhan umum"),
    ("referral", "Rujukan"),
    ("education", "Edukasi"),
    ("wellness", "Hidup sehat"),
    ("red_flag", "Red-flag"),
]
W = D = 100          # footprint of a block, in plan units
V3_HEIGHT = 170      # height of the v3 block; the seed block uses the same scale
GAP = 150            # offset of the v3 block along +x and -y
MARGIN = 24          # floor beyond the blocks
FLOOR_T = 12         # floor thickness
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


def block(ox, oy, counts, k, cls):
    out, z = [], 0.0
    top = sum(counts[c] for c, _ in ORDER) * k
    back = [
        f'<polyline class="lo" points="{pts(P(ox, oy + D, 0), P(ox, oy, 0), P(ox + W, oy, 0))}"/>',
        f'<line class="lo" x1="{P(ox, oy, 0)[0]:.1f}" y1="{P(ox, oy, 0)[1]:.1f}" x2="{P(ox, oy, top)[0]:.1f}" y2="{P(ox, oy, top)[1]:.1f}"/>',
    ]
    out.append(f'<g class="back {cls}">' + "".join(back) + "</g>")
    for i, (cat, _) in enumerate(ORDER):
        h = counts[cat] * k
        z0, z1 = z, z + h
        last = i == len(ORDER) - 1
        g = [
            f'<polygon class="fl" points="{pts(P(ox, oy + D, z0), P(ox + W, oy + D, z0), P(ox + W, oy + D, z1), P(ox, oy + D, z1))}"/>',
            f'<polygon class="fr" points="{pts(P(ox + W, oy, z0), P(ox + W, oy + D, z0), P(ox + W, oy + D, z1), P(ox + W, oy, z1))}"/>',
        ]
        if last:
            g.append(f'<polygon class="ft" points="{pts(P(ox, oy, z1), P(ox + W, oy, z1), P(ox + W, oy + D, z1), P(ox, oy + D, z1))}"/>')
            g.append(f'<polygon class="ln" points="{pts(P(ox, oy, z1), P(ox + W, oy, z1), P(ox + W, oy + D, z1), P(ox, oy + D, z1))}"/>')
        g.append(f'<polyline class="ln" points="{pts(P(ox, oy + D, z1), P(ox + W, oy + D, z1), P(ox + W, oy, z1))}"/>')
        g.append(f'<polyline class="ln" points="{pts(P(ox, oy + D, z1), P(ox, oy + D, z0))}"/>')
        g.append(f'<polyline class="ln" points="{pts(P(ox + W, oy + D, z1), P(ox + W, oy + D, z0))}"/>')
        g.append(f'<polyline class="ln" points="{pts(P(ox + W, oy, z1), P(ox + W, oy, z0))}"/>')
        rf = " rf" if cat == "red_flag" else ""
        out.append(f'<g class="sl{rf}" data-cat="{cat}">' + "".join(g) + "</g>")
        z = z1
    return "".join(out), top


def main():
    seed, n_seed = count(ROOT / "datasets" / "original_dataset.jsonl")
    v3, n_v3 = count(ROOT / "datasets" / "improved_dataset_v3.jsonl")
    k = V3_HEIGHT / n_v3
    blocks = [(0, 0, seed, "seed"), (GAP, -GAP, v3, "v3")]

    x0, x1 = -MARGIN, GAP + W + MARGIN
    y0, y1 = -GAP - MARGIN, D + MARGIN
    corners = [P(x0, y0, 0), P(x1, y0, 0), P(x1, y1, 0), P(x0, y1, 0)]
    floor = [
        f'<polygon class="fl" points="{pts(P(x0, y1, 0), P(x1, y1, 0), P(x1, y1, -FLOOR_T), P(x0, y1, -FLOOR_T))}"/>',
        f'<polygon class="fr" points="{pts(P(x1, y0, 0), P(x1, y1, 0), P(x1, y1, -FLOOR_T), P(x1, y0, -FLOOR_T))}"/>',
        f'<polygon class="ft" points="{pts(*corners)}"/>',
    ]
    for zl in (-3, -6, -9):
        floor.append(f'<polyline class="lam" points="{pts(P(x0, y1, zl), P(x1, y1, zl), P(x1, y0, zl))}"/>')
    floor.append(f'<polygon class="ln" points="{pts(*corners)}"/>')
    floor.append(f'<polyline class="ln" points="{pts(P(x0, y1, 0), P(x0, y1, -FLOOR_T), P(x1, y1, -FLOOR_T), P(x1, y0, -FLOOR_T), P(x1, y0, 0))}"/>')
    floor.append(f'<line class="ln" x1="{P(x1, y1, 0)[0]:.1f}" y1="{P(x1, y1, 0)[1]:.1f}" x2="{P(x1, y1, -FLOOR_T)[0]:.1f}" y2="{P(x1, y1, -FLOOR_T)[1]:.1f}"/>')

    parts, tops = [], {}
    for ox, oy, c, name in blocks:
        svg, top = block(ox, oy, c, k, name)
        parts.append(svg)
        tops[name] = (ox, oy, top)

    # view box around everything; the captions sit in a row under the drawing, so no label crosses a line
    xs = [p[0] for p in corners] + [P(x1, y1, -FLOOR_T)[0]]
    ys_bottom = P(x1, y1, -FLOOR_T)[1]
    vb_x0, vb_x1 = min(xs) - 8, max(xs) + 8
    vb_y0 = P(GAP, -GAP, tops["v3"][2])[1] - 8
    vb_y1 = ys_bottom + 8
    vw, vh = vb_x1 - vb_x0, vb_y1 - vb_y0
    pct = lambda x, y: (100 * (x - vb_x0) / vw, 100 * (y - vb_y0) / vh)

    caps = []
    for (ox, oy, c, name), label, n in zip(blocks, ("Seed", "v3"), (n_seed, n_v3)):
        lx, _ = pct(P(ox + W / 2, oy + D / 2, 0)[0], 0)   # under the centre of the block's footprint
        caps.append(f'<span class="cap" style="left:{lx:.2f}%">{label} · <b data-count="{n}">{idn(n)}</b> baris</span>')

    legend = []
    for cat, name in reversed(ORDER):
        sw = "sw rf" if cat == "red_flag" else "sw"
        legend.append(
            f'<li data-cat="{cat}" tabindex="0"><span class="{sw}"></span><span>{name}</span>'
            f'<span class="n">{seed[cat]} <i>→</i> {(f"<b>{idn(v3[cat])}</b>" if cat == "red_flag" else idn(v3[cat]))}</span></li>'
        )
    legend.append(f'<li class="total"><span></span><span>Total</span><span class="n">{n_seed} <i>→</i> {idn(n_v3)}</span></li>')

    label = (f"Dua balok kaca. Seed {n_seed} baris dan v3 {idn(n_v3)} baris, diiris per kategori: "
             + ", ".join(f"{name} {seed[c]} jadi {idn(v3[c])}" for c, name in reversed(ORDER)) + ".")
    scene = (
        f'<div class="scene"><div class="tilt">'
        f'<svg viewBox="{vb_x0:.1f} {vb_y0:.1f} {vw:.1f} {vh:.1f}" role="img" aria-label="{label}">'
        f'<g class="floor">{"".join(floor)}</g>{"".join(parts)}</svg>'
        f'{"".join(caps)}</div></div>'
        f'<ul class="legend">{"".join(legend)}</ul>'
    )

    sil = [f"M{pts(*corners).replace(' ', ' L')}Z"]
    for ox, oy, top in tops.values():
        ring = [P(ox, oy + D, 0), P(ox + W, oy + D, 0), P(ox + W, oy, 0), P(ox + W, oy, top), P(ox, oy, top), P(ox, oy + D, top)]
        sil.append(f"M{pts(*ring).replace(' ', ' L')}Z")
        sil.append(f"M{pts(P(ox, oy + D, top), P(ox + W, oy + D, top), P(ox + W, oy, top)).replace(' ', ' L')}")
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
    print(f"scene written: seed {n_seed}, v3 {n_v3}, viewBox {vw:.0f}x{vh:.0f}")


if __name__ == "__main__":
    main()
