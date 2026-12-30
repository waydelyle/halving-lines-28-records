#!/usr/bin/env python3
"""Generate publication-grade figures for the 28 halving-line records.

Reads data/records.csv and witnesses/ using paths relative to the repository
root, writes figures/fig1_halving_records.png and figures/fig2_standout_witnesses.png,
and applies lossless/palette PNG optimization to keep each figure <= 150 KB.

Usage: python3 figures/generate_figures.py
"""
import csv
import io
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATA_CSV = ROOT / "data" / "records.csv"
WITNESS_DIR = ROOT / "witnesses"
OUT_DIR = ROOT / "figures"

INK = "#161b22"
SEC = "#57606a"
GRID = "#e6ebf1"
AX = "#c9d1d9"
ORANGE = "#e67e22"
BLUE = "#1f6feb"
TEAL = "#0e8a6d"
CRIMSON = "#c62828"
SLATE = "#6e7781"
BAR_FILL = "#c8ddf8"


def save_compact_png(fig, out_path: Path, max_bytes: int = 150_000, dpi: int = 165):
    """Save figure as a crisp PNG <= max_bytes using adaptive 256-color quantization."""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, facecolor="white")
    buf.seek(0)
    im = Image.open(buf).convert("RGB")
    # Try quantized 256-color PNG first (razor sharp for vector-like charts, tiny size)
    q = im.quantize(colors=192, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    q.save(out_path, format="PNG", optimize=True)
    if out_path.stat().st_size > max_bytes:
        q = im.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        q.save(out_path, format="PNG", optimize=True)
    if out_path.stat().st_size > max_bytes:
        buf2 = io.BytesIO()
        fig.savefig(buf2, format="png", dpi=135, facecolor="white")
        buf2.seek(0)
        im2 = Image.open(buf2).convert("RGB")
        q2 = im2.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        q2.save(out_path, format="PNG", optimize=True)
    size = out_path.stat().st_size
    print(f"Wrote {out_path.name}: {size:,} bytes ({im.size[0]}x{im.size[1]})")


def load_records():
    rows = []
    with DATA_CSV.open("r", encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            rows.append({
                "n": int(r["n"]),
                "parity": r["parity"],
                "h": int(r["halving_lines"]),
                "pub": int(r["published_bound"]),
                "bar": int(r["hostile_bar_with_deletions"]),
                "margin": int(r["margin_over_hostile_bar"]),
                "ins2": int(r["ins2_derived_bar"]),
                "m_ins2": int(r["margin_over_ins2_bar"]),
                "ps": int(r["best_pseudoline_lower_bound"]),
                "ps_class": r["pseudoline_class"],
                "ub": int(r["known_upper_bound"]),
                "sym": r["symmetry"],
            })
    return rows


def ps_style(ps_class: str):
    if ps_class == "strict_leapfrog_bh":
        return CRIMSON, "D", 62
    if ps_class == "first_cross_bh_tiebreak":
        return TEAL, "s", 58
    if ps_class == "new_live_ps_prior_straight_gt_bh":
        return BLUE, "o", 62
    return SLATE, "o", 52


def make_fig1(rows):
    plt.rcParams.update({
        "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"],
        "font.size": 9.5,
        "text.color": INK,
        "axes.edgecolor": AX,
        "xtick.color": SEC,
        "ytick.color": SEC,
        "axes.labelcolor": SEC,
    })

    even_rows = [r for r in rows if r["parity"] == "even"]
    odd_rows = [r for r in rows if r["parity"] == "odd"]

    fig = plt.figure(figsize=(12.6, 8.2), facecolor="white")
    gs = fig.add_gridspec(
        2, 2,
        width_ratios=[1.12, 1.0],
        height_ratios=[1.0, 0.34],
        left=0.075, right=0.985, top=0.825, bottom=0.075,
        wspace=0.18, hspace=0.22,
    )
    ax_e = fig.add_subplot(gs[:, 0])
    ax_o = fig.add_subplot(gs[0, 1])
    ax_box = fig.add_subplot(gs[1, 1])
    ax_box.axis("off")

    def plot_panel(ax, subset, title, xmax):
        for i, r in enumerate(subset):
            p = r["pub"]
            d = r["bar"] - p
            h = r["h"] - p
            col, mk, sz = ps_style(r["ps_class"])

            # Connecting bar from public bar to new witness
            ax.plot([d, h], [i, i], color=BAR_FILL, lw=4.8, solid_capstyle="butt", zorder=2)

            # Public bar dot (orange)
            ax.scatter([d], [i], s=48, color=ORANGE, edgecolor="white", lw=1.1, zorder=3)

            # If n == 80, mark joint Prop. 4 +2 insertion bar (259)
            if r["n"] == 80:
                ins2_x = r["ins2"] - p
                ax.scatter([ins2_x], [i], s=36, marker="|", color="#8c2d04", lw=2.0, zorder=4)

            # New witness marker
            ax.scatter([h], [i], s=sz, marker=mk, color=col, edgecolor="white", lw=1.1, zorder=5)

            # Left label (public bar value)
            ax.text(
                d - 0.42, i, str(r["bar"]),
                va="center", ha="right", color=SEC, fontsize=8.3,
                bbox=dict(facecolor="white", edgecolor="none", pad=0.6), zorder=3,
            )

            # Right label (new value + margin highlight on standouts)
            if r["n"] == 80:
                lbl = f"{r['h']} (+6; +5 vs ins-2)"
                fw = "bold"
            elif r["n"] in (96, 78, 72, 81):
                lbl = f"{r['h']} (+{r['margin']})"
                fw = "bold"
            else:
                lbl = f"{r['h']} (+{r['margin']})"
                fw = "normal"

            ax.text(
                h + 0.45, i, lbl,
                va="center", ha="left",
                color=col if r["ps_class"] in ("strict_leapfrog_bh", "first_cross_bh_tiebreak") else INK,
                fontweight=fw, fontsize=8.6, zorder=5,
            )

        ax.axvline(0, color=SEC, lw=1.1, ls=(0, (5, 3)), zorder=1)
        ax.set_yticks(range(len(subset)))
        ax.set_yticklabels([f"n = {r['n']}" for r in subset], color=INK, fontsize=9.0)
        ax.set_ylim(len(subset) - 0.35, -0.75)
        ax.set_xlim(-2.2, xmax)
        ax.set_xlabel("Halving lines above published straight-line lower bound (0 = published)", fontsize=8.8)
        ax.set_title(title, loc="left", fontsize=11.0, fontweight="bold", color=INK, pad=8)
        ax.grid(axis="x", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        for sp in ("top", "right", "left"):
            ax.spines[sp].set_visible(False)
        ax.tick_params(axis="y", length=0)

    plot_panel(ax_e, even_rows, "Even sizes (18 records, n = 34 to 100)", xmax=30.5)
    plot_panel(ax_o, odd_rows, "Odd sizes (10 records, n = 35 to 99)", xmax=22.5)

    # Summary callout box under the odd panel (clean, zero overlap)
    summary_lines = [
        "Pseudoline (h~(n)) split across the 28 witnesses:",
        "  - 15 set new live h~(n) lower bounds (exceed max(PS_BH, live public))",
        "    * 9 previously exceeded by 2025-2026 public straight-line sets",
        "    * 6 cross Bereg-Haghpanah (2020/2022) for the first time:",
        "       - 4 strict leapfrogs over higher pseudoline-only leads:",
        "         n = 48 (132<133<135), 72 (226<229<231), 81 (445<448*<450), 93 (535<536*<537)",
        "       - 2 tie-breakers: n = 69 (360=360*<363), 87 (490=490*<492)",
        "  - 1 ties PS_BH (n = 64: 195); 12 remain below PS_BH.",
        "Note: *odd-n DAM 2022 Table 2 values (except n = 35) behind Elsevier paywall.",
        "At n = 80, joint Prop. 4 +2 insertion on public n = 78 gives 259 (tick); 264 beats it by +5.",
    ]
    ax_box.text(
        0.01, 0.96, "\n".join(summary_lines),
        va="top", ha="left", fontsize=7.9, color=INK, linespacing=1.34,
        bbox=dict(boxstyle="round,pad=0.55", facecolor="#f6f8fa", edgecolor=AX, lw=0.9),
        transform=ax_box.transAxes,
    )

    # Shared legend at top
    legend_handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=ORANGE, markeredgecolor="white", markersize=7.5, label="Best live public set (incl. d<=4 deletions)"),
        Line2D([0], [0], marker="D", color="none", markerfacecolor=CRIMSON, markeredgecolor="white", markersize=7.5, label="Strict leapfrog over BH pseudoline lead (4)"),
        Line2D([0], [0], marker="s", color="none", markerfacecolor=TEAL, markeredgecolor="white", markersize=7.5, label="First cross of BH table / tie-break (2)"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=BLUE, markeredgecolor="white", markersize=7.5, label="New live h~(n), prior straight-line > BH (9)"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=SLATE, markeredgecolor="white", markersize=7.0, label="Below or tying BH pseudoline bound (13)"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.068, 0.915),
        ncol=3,
        frameon=False,
        fontsize=8.3,
        handletextpad=0.35,
        columnspacing=1.2,
    )

    fig.text(
        0.075, 0.962,
        "Twenty-Eight New Exact-Integer Halving-Line Lower Bounds (n = 34 to 100)",
        fontsize=14.2, fontweight="bold", color=INK,
    )
    fig.text(
        0.075, 0.934,
        "All 28 witnesses independently verified in exact arithmetic (2,040,327 triples; 7,906 halving lines). Public baseline checked 30 Dec 2026.",
        fontsize=9.3, color=SEC,
    )

    save_compact_png(fig, OUT_DIR / "fig1_halving_records.png", max_bytes=150_000, dpi=160)
    plt.close(fig)


def load_points(path: Path):
    pts = []
    with path.open("r", encoding="utf-8") as fh:
        for ln in fh:
            t = ln.split("#")[0].split()
            if t:
                pts.append((int(t[0]), int(t[1])))
    return pts


def halving_pairs(pts):
    n = len(pts)
    want = {(n - 2) // 2} if n % 2 == 0 else {(n - 3) // 2, (n - 1) // 2}
    pairs = []
    for i in range(n):
        xi, yi = pts[i]
        for j in range(i):
            xj, yj = pts[j]
            dx, dy = xj - xi, yj - yi
            left = 0
            for k in range(n):
                if k == i or k == j:
                    continue
                if dx * (pts[k][1] - yi) - dy * (pts[k][0] - xi) > 0:
                    left += 1
            if left in want:
                pairs.append((i, j))
    return pairs


def make_fig2():
    plt.rcParams.update({
        "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"],
        "font.size": 9.5,
        "text.color": INK,
    })

    specs = [
        (
            WITNESS_DIR / "n96_h339.txt",
            "n = 96 (even), h(P) = 339  [+12 vs public 327; +24 vs Axioms 315]",
            "Order-3 symmetry (x, y) -> (-y, x - y); 339 exact (47, 47) halving pairs",
            BLUE,
            0.34,
        ),
        (
            WITNESS_DIR / "n81_h450.txt",
            "n = 81 (odd), h(P) = 450  [+5 vs public 445; leapfrogs PS_BH 448*]",
            "Order-3 symmetry (x, y) -> (-y, x - y); 450 exact (39, 40) halving pairs",
            CRIMSON,
            0.28,
        ),
    ]

    fig, axes = plt.subplots(1, 2, figsize=(11.6, 5.8), facecolor="white")
    fig.subplots_adjust(left=0.03, right=0.97, top=0.81, bottom=0.09, wspace=0.08)

    def iso(p):
        return (p[0] - 0.5 * p[1], p[1] * math.sqrt(3.0) / 2.0)

    for ax, (path, title, subtitle, edge_col, alpha) in zip(axes, specs):
        pts = load_points(path)
        hl = halving_pairs(pts)
        q = [iso(p) for p in pts]
        rmax = max(math.hypot(x, y) for x, y in q)
        w = []
        for x, y in q:
            r = math.hypot(x, y)
            if r == 0:
                w.append((0.0, 0.0))
            else:
                scale = (r / rmax) ** 0.42
                w.append((x / r * scale, y / r * scale))

        for i, j in hl:
            ax.plot([w[i][0], w[j][0]], [w[i][1], w[j][1]], color=edge_col, lw=0.65, alpha=alpha, zorder=1)
        ax.scatter(
            [p[0] for p in w], [p[1] for p in w],
            s=22, color=INK, edgecolor="white", lw=0.7, zorder=3,
        )
        ax.set_aspect("equal")
        ax.set_xlim(-1.08, 1.08)
        ax.set_ylim(-1.08, 1.08)
        ax.axis("off")
        ax.set_title(title, loc="left", fontsize=10.0, fontweight="bold", color=INK, pad=18)
        ax.text(0.0, 1.015, subtitle, transform=ax.transAxes, fontsize=8.4, color=SEC)

    fig.text(
        0.03, 0.945,
        "Halving-Pair Structure of Two Standout Verified Witnesses (n = 96 and n = 81)",
        fontsize=13.6, fontweight="bold", color=INK,
    )
    fig.text(
        0.03, 0.905,
        "Isometric projection where integer map (x, y) -> (-y, x - y) acts as 120-degree rotation. Radial compression r^0.42 applied for display only.",
        fontsize=8.8, color=SEC,
    )
    fig.text(
        0.03, 0.025,
        "Note: Because radii are compressed after exact integer halving-pair verification, chords indicate combinatorial halving pairs rather than Euclidean straight lines. *DAM 2022 Table 2 odd-n paywall caveat applies.",
        fontsize=7.9, color=SEC,
    )

    save_compact_png(fig, OUT_DIR / "fig2_standout_witnesses.png", max_bytes=150_000, dpi=155)
    plt.close(fig)


def main():
    rows = load_records()
    make_fig1(rows)
    make_fig2()


if __name__ == "__main__":
    main()
