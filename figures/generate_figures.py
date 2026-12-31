#!/usr/bin/env python3
"""Generate publication-grade figures for the 28 halving-line records.

Reads data/records.csv and witnesses/ using single-read validated paths relative
to the repository root, verifies witness invariants and full PNG structure plus
Pillow decode checks, and atomically publishes figures/fig1_halving_records.png
and figures/fig2_standout_witnesses.png via dir_fd-safe staging.

Usage:
  python3 figures/generate_figures.py
  python3 figures/generate_figures.py --check-only
  python3 figures/generate_figures.py -o /path/to/external/dir
  python3 figures/generate_figures.py --selftest
"""
from __future__ import annotations

import argparse
import io
import math
import os
import shutil
import struct
import sys
import tempfile
import zlib
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

_VERIF_DIR = os.path.join(os.path.dirname(__file__) or ".", "..", "verification")
if _VERIF_DIR not in sys.path:
    sys.path.insert(0, _VERIF_DIR)

import release_integrity as ri  # noqa: E402

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from PIL import Image  # noqa: E402

SCRIPT_PATH = ri.resolve_safe_path(__file__)
ROOT = SCRIPT_PATH.parent.parent
CANONICAL_FIG_NAMES = (
    "fig1_halving_records.png",
    "fig2_standout_witnesses.png",
)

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


def encode_compact_png_bytes(fig, max_bytes: int = ri.MAX_PNG_BYTES, dpi: int = 165) -> bytes:
    """Render figure into crisp quantized PNG bytes <= max_bytes without touching disk."""
    ri.require_int(max_bytes, "max_bytes")
    ri.require_int(dpi, "dpi")
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, facecolor="white")
    buf.seek(0)
    with Image.open(buf) as raw_im:
        im = raw_im.convert("RGB")

    def quant_bytes(image: Image.Image, colors: int) -> bytes:
        q = image.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        out = io.BytesIO()
        q.save(out, format="PNG", optimize=True)
        return out.getvalue()

    data = quant_bytes(im, 192)
    if len(data) > max_bytes:
        data = quant_bytes(im, 128)
    if len(data) > max_bytes:
        buf2 = io.BytesIO()
        fig.savefig(buf2, format="png", dpi=135, facecolor="white")
        buf2.seek(0)
        with Image.open(buf2) as raw_im2:
            im2 = raw_im2.convert("RGB")
        data = quant_bytes(im2, 128)
    return data


def ps_style(ps_class: str) -> tuple[str, str, int]:
    if ps_class == "strict_leapfrog_bh":
        return CRIMSON, "D", 62
    if ps_class == "first_cross_bh_tiebreak":
        return TEAL, "s", 58
    if ps_class == "new_live_ps_prior_straight_gt_bh":
        return BLUE, "o", 62
    return SLATE, "o", 52


def render_fig1_bytes(rows: list[dict[str, Any]]) -> bytes:
    plt.rcParams.update(
        {
            "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"],
            "font.size": 9.5,
            "text.color": INK,
            "axes.edgecolor": AX,
            "xtick.color": SEC,
            "ytick.color": SEC,
            "axes.labelcolor": SEC,
        }
    )

    even_rows = [r for r in rows if r["parity"] == "even"]
    odd_rows = [r for r in rows if r["parity"] == "odd"]
    ri.require(len(even_rows) == 18 and len(odd_rows) == 10, "unexpected even/odd record split")

    fig = plt.figure(figsize=(12.6, 8.2), facecolor="white")
    try:
        gs = fig.add_gridspec(
            2,
            2,
            width_ratios=[1.12, 1.0],
            height_ratios=[1.0, 0.34],
            left=0.075,
            right=0.985,
            top=0.825,
            bottom=0.075,
            wspace=0.18,
            hspace=0.22,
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

                ax.plot([d, h], [i, i], color=BAR_FILL, lw=4.8, solid_capstyle="butt", zorder=2)
                ax.scatter([d], [i], s=48, color=ORANGE, edgecolor="white", lw=1.1, zorder=3)

                if r["n"] == 80:
                    ins2_x = r["ins2"] - p
                    ax.scatter([ins2_x], [i], s=36, marker="|", color="#8c2d04", lw=2.0, zorder=4)

                ax.scatter([h], [i], s=sz, marker=mk, color=col, edgecolor="white", lw=1.1, zorder=5)

                ax.text(
                    d - 0.42,
                    i,
                    str(r["bar"]),
                    va="center",
                    ha="right",
                    color=SEC,
                    fontsize=8.3,
                    bbox=dict(facecolor="white", edgecolor="none", pad=0.6),
                    zorder=3,
                )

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
                    h + 0.45,
                    i,
                    lbl,
                    va="center",
                    ha="left",
                    color=col if r["ps_class"] in ("strict_leapfrog_bh", "first_cross_bh_tiebreak") else INK,
                    fontweight=fw,
                    fontsize=8.6,
                    zorder=5,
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
            0.01,
            0.96,
            "\n".join(summary_lines),
            va="top",
            ha="left",
            fontsize=7.9,
            color=INK,
            linespacing=1.34,
            bbox=dict(boxstyle="round,pad=0.55", facecolor="#f6f8fa", edgecolor=AX, lw=0.9),
            transform=ax_box.transAxes,
        )

        legend_handles = [
            Line2D(
                [0],
                [0],
                marker="o",
                color="none",
                markerfacecolor=ORANGE,
                markeredgecolor="white",
                markersize=7.5,
                label="Best live public set (incl. d<=4 deletions)",
            ),
            Line2D(
                [0],
                [0],
                marker="D",
                color="none",
                markerfacecolor=CRIMSON,
                markeredgecolor="white",
                markersize=7.5,
                label="Strict leapfrog over BH pseudoline lead (4)",
            ),
            Line2D(
                [0],
                [0],
                marker="s",
                color="none",
                markerfacecolor=TEAL,
                markeredgecolor="white",
                markersize=7.5,
                label="First cross of BH table / tie-break (2)",
            ),
            Line2D(
                [0],
                [0],
                marker="o",
                color="none",
                markerfacecolor=BLUE,
                markeredgecolor="white",
                markersize=7.5,
                label="New live h~(n), prior straight-line > BH (9)",
            ),
            Line2D(
                [0],
                [0],
                marker="o",
                color="none",
                markerfacecolor=SLATE,
                markeredgecolor="white",
                markersize=7.0,
                label="Below or tying BH pseudoline bound (13)",
            ),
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
            0.075,
            0.962,
            "Twenty-Eight New Exact-Integer Halving-Line Lower Bounds (n = 34 to 100)",
            fontsize=14.2,
            fontweight="bold",
            color=INK,
        )
        fig.text(
            0.075,
            0.934,
            "All 28 witnesses independently verified in exact arithmetic (2,040,327 triples; 7,906 halving lines). Public baseline checked 30 Dec 2026.",
            fontsize=9.3,
            color=SEC,
        )

        return encode_compact_png_bytes(fig, max_bytes=ri.MAX_PNG_BYTES, dpi=160)
    finally:
        plt.close(fig)


def halving_pairs_exact(pts: list[tuple[int, int]], label: str) -> list[tuple[int, int]]:
    """Compute exact halving pairs while enforcing distinctness and general position."""
    n = len(pts)
    ri.require(n >= 4 and len(set(pts)) == n, f"{label}: repeated point or too few points")
    want = {(n - 2) // 2} if n % 2 == 0 else {(n - 3) // 2, (n - 1) // 2}
    pairs: list[tuple[int, int]] = []
    for i in range(n):
        xi, yi = pts[i]
        for j in range(i):
            xj, yj = pts[j]
            dx, dy = xj - xi, yj - yi
            left = 0
            for k in range(n):
                if k == i or k == j:
                    continue
                det = dx * (pts[k][1] - yi) - dy * (pts[k][0] - xi)
                ri.require(det != 0, f"{label}: collinear triple ({i}, {j}, {k})")
                if det > 0:
                    left += 1
            if left in want:
                pairs.append((i, j))
    return pairs


def render_fig2_bytes(
    pts96: list[tuple[int, int]],
    hl96: list[tuple[int, int]],
    pts81: list[tuple[int, int]],
    hl81: list[tuple[int, int]],
) -> bytes:
    plt.rcParams.update(
        {
            "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"],
            "font.size": 9.5,
            "text.color": INK,
        }
    )

    specs = [
        (
            pts96,
            hl96,
            "n = 96 (even), h(P) = 339  [+12 vs public 327; +24 vs Axioms 315]",
            "Order-3 symmetry (x, y) -> (-y, x - y); 339 exact (47, 47) halving pairs",
            BLUE,
            0.34,
        ),
        (
            pts81,
            hl81,
            "n = 81 (odd), h(P) = 450  [+5 vs public 445; leapfrogs PS_BH 448*]",
            "Order-3 symmetry (x, y) -> (-y, x - y); 450 exact (39, 40) halving pairs",
            CRIMSON,
            0.28,
        ),
    ]

    fig, axes = plt.subplots(1, 2, figsize=(11.6, 5.8), facecolor="white")
    try:
        fig.subplots_adjust(left=0.03, right=0.97, top=0.81, bottom=0.09, wspace=0.08)

        def iso(p: tuple[int, int]) -> tuple[float, float]:
            return (p[0] - 0.5 * p[1], p[1] * math.sqrt(3.0) / 2.0)

        for ax, (pts, hl, title, subtitle, edge_col, alpha) in zip(axes, specs):
            q = [iso(p) for p in pts]
            rmax = max(math.hypot(x, y) for x, y in q)
            ri.require(rmax > 0.0, "degenerate witness radius")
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
                [p[0] for p in w],
                [p[1] for p in w],
                s=22,
                color=INK,
                edgecolor="white",
                lw=0.7,
                zorder=3,
            )
            ax.set_aspect("equal")
            ax.set_xlim(-1.08, 1.08)
            ax.set_ylim(-1.08, 1.08)
            ax.axis("off")
            ax.set_title(title, loc="left", fontsize=10.0, fontweight="bold", color=INK, pad=18)
            ax.text(0.0, 1.015, subtitle, transform=ax.transAxes, fontsize=8.4, color=SEC)

        fig.text(
            0.03,
            0.945,
            "Halving-Pair Structure of Two Standout Verified Witnesses (n = 96 and n = 81)",
            fontsize=13.6,
            fontweight="bold",
            color=INK,
        )
        fig.text(
            0.03,
            0.905,
            "Isometric projection where integer map (x, y) -> (-y, x - y) acts as 120-degree rotation. Radial compression r^0.42 applied for display only.",
            fontsize=8.8,
            color=SEC,
        )
        fig.text(
            0.03,
            0.025,
            "Note: Because radii are compressed after exact integer halving-pair verification, chords indicate combinatorial halving pairs rather than Euclidean straight lines. *DAM 2022 Table 2 odd-n paywall caveat applies.",
            fontsize=7.9,
            color=SEC,
        )

        return encode_compact_png_bytes(fig, max_bytes=ri.MAX_PNG_BYTES, dpi=155)
    finally:
        plt.close(fig)


def generate_figures(
    repo_root: Path,
    raw_output_dir: str | os.PathLike[str] | None,
    *,
    check_only: bool = False,
) -> dict[str, tuple[int, int, int, str]]:
    """Validate output binding, run single-read preflight, render, validate, and publish."""
    safe_root = ri.resolve_safe_path(repo_root)
    excluded = frozenset(f"figures/{name}" for name in CANONICAL_FIG_NAMES)
    protected_inodes = ri.collect_protected_inodes(safe_root, excluded_rel_paths=excluded)

    requested_out = str(safe_root / "figures") if raw_output_dir is None else os.fspath(raw_output_dir)

    # 1. Validate & bind output directory (or nearest existing ancestor) BEFORE preflight and rendering
    with ri.bind_output_directory(
        safe_root,
        requested_out,
        canonical_dir_rel="figures",
        canonical_filenames=CANONICAL_FIG_NAMES,
        protected_inodes=protected_inodes,
    ) as bound_dir:
        # 2. Single-read preflight using bytes_cache
        bytes_cache: dict[str, bytes] = {}

        records_raw = ri.get_repo_bytes(safe_root, "data/records.csv", bytes_cache)
        ri.require(
            ri.sha256_bytes(records_raw) == ri.IMMUTABLE_RELEASE_SHA256["data/records.csv"],
            "preflight: data/records.csv digest mismatch against pinned release SHA-256",
        )
        rows = ri.parse_records_csv(records_raw)

        w96_rel = "witnesses/n96_h339.txt"
        w81_rel = "witnesses/n81_h450.txt"
        w96_raw = ri.get_repo_bytes(safe_root, w96_rel, bytes_cache)
        w81_raw = ri.get_repo_bytes(safe_root, w81_rel, bytes_cache)
        ri.require(
            ri.sha256_bytes(w96_raw) == ri.IMMUTABLE_RELEASE_SHA256[w96_rel],
            f"preflight: {w96_rel} digest mismatch against pinned release SHA-256",
        )
        ri.require(
            ri.sha256_bytes(w81_raw) == ri.IMMUTABLE_RELEASE_SHA256[w81_rel],
            f"preflight: {w81_rel} digest mismatch against pinned release SHA-256",
        )

        pts96 = ri.parse_witness_points(w96_raw, w96_rel)
        pts81 = ri.parse_witness_points(w81_raw, w81_rel)
        ri.require(len(pts96) == 96 and ri.check_order3_symmetry(pts96), "preflight: n96 witness invalid")
        ri.require(len(pts81) == 81 and ri.check_order3_symmetry(pts81), "preflight: n81 witness invalid")

        hl96 = halving_pairs_exact(pts96, w96_rel)
        hl81 = halving_pairs_exact(pts81, w81_rel)
        ri.require(len(hl96) == 339, f"preflight: n96 halving pair count {len(hl96)} != 339")
        ri.require(len(hl81) == 450, f"preflight: n81 halving pair count {len(hl81)} != 450")

        zenodo_raw = ri.get_repo_bytes(safe_root, ".zenodo.json", bytes_cache)
        ri.validate_zenodo_json(zenodo_raw)

        # In --check-only mode on canonical figures/, also validate shipped PNG files on disk
        if check_only and bound_dir.is_canonical_figures_dir:
            for fname in CANONICAL_FIG_NAMES:
                frel = f"figures/{fname}"
                shipped_raw = ri.get_repo_bytes(safe_root, frel, bytes_cache)
                ri.validate_png_bytes(
                    shipped_raw,
                    frel,
                    max_bytes=ri.MAX_PNG_BYTES,
                    expected_sha256=ri.CANONICAL_FIGURE_SHA256[fname],
                    check_pillow=True,
                )

        # 3. Render both figures in memory and run full PNG + Pillow + canonical SHA-256 validation
        rendered: list[tuple[str, bytes]] = [
            ("fig1_halving_records.png", render_fig1_bytes(rows)),
            ("fig2_standout_witnesses.png", render_fig2_bytes(pts96, hl96, pts81, hl81)),
        ]

        summary: dict[str, tuple[int, int, int, str]] = {}
        for fname, png_bytes in rendered:
            w, h = ri.validate_png_bytes(
                png_bytes,
                fname,
                max_bytes=ri.MAX_PNG_BYTES,
                expected_sha256=ri.CANONICAL_FIGURE_SHA256[fname],
                check_pillow=True,
            )
            digest = ri.sha256_bytes(png_bytes)
            summary[fname] = (len(png_bytes), w, h, digest)

        # 4. Atomic dir_fd publish (only when not --check-only)
        if check_only:
            for fname, (size, w, h, digest) in summary.items():
                print(f"[CHECK OK] {fname}: {size:,} bytes ({w}x{h}) sha256={digest}")
        else:
            for fname, png_bytes in rendered:
                out_path = ri.publish_bytes_atomic(bound_dir, fname, png_bytes, protected_inodes)
                size, w, h, digest = summary[fname]
                print(f"Wrote {out_path.name}: {size:,} bytes ({w}x{h}) sha256={digest}")

        return summary


def _make_png_chunk(ctype: bytes, cdata: bytes) -> bytes:
    crc = zlib.crc32(ctype + cdata) & 0xFFFFFFFF
    return struct.pack(">I", len(cdata)) + ctype + cdata + struct.pack(">I", crc)


def run_selftest() -> None:
    def expect_reject(fn, label: str) -> None:
        try:
            fn()
        except ValueError:
            return
        raise ValueError(f"selftest expected ValueError for: {label}")

    tmp_root = Path(tempfile.mkdtemp(prefix="gen_figs_st_"))
    try:
        # 1. External output dir (nonexistent tail created via dir_fd) + canonical SHA-256 check
        ext_out = tmp_root / "nested" / "figs_out"
        summary = generate_figures(ROOT, ext_out, check_only=False)
        for fname in CANONICAL_FIG_NAMES:
            out_file = ext_out / fname
            ri.require(out_file.is_file(), f"selftest: missing rendered {fname}")
            raw = out_file.read_bytes()
            ri.require(
                ri.sha256_bytes(raw) == ri.CANONICAL_FIGURE_SHA256[fname],
                f"selftest: rendered {fname} SHA-256 mismatch",
            )
            ri.require(summary[fname][3] == ri.CANONICAL_FIGURE_SHA256[fname], "selftest summary mismatch")

        # 2. --check-only produces zero files in a fresh directory
        chk_out = tmp_root / "check_only_dir"
        generate_figures(ROOT, chk_out, check_only=True)
        ri.require(not chk_out.exists(), "selftest: --check-only must not create output directory")

        # 3. Hostile output paths: symlink dir, .git, non-canonical in-repo dir, file/.., sym/..
        sym_out = tmp_root / "sym_out"
        os.symlink(ext_out, sym_out)
        expect_reject(lambda: generate_figures(ROOT, sym_out), "symlink output dir")
        expect_reject(lambda: generate_figures(ROOT, f"{sym_out}/../other"), "sym/../other")

        sentinel_file = tmp_root / "sentinel.txt"
        sentinel_file.write_bytes(b"UNCHANGED\n")
        expect_reject(lambda: generate_figures(ROOT, f"{sentinel_file}/../other"), "file/../other")
        expect_reject(lambda: generate_figures(ROOT, f"{sentinel_file}/."), "file/.")
        expect_reject(lambda: generate_figures(ROOT, ROOT), "repo root as output dir")
        expect_reject(lambda: generate_figures(ROOT, ROOT / "data"), "in-repo data/ output dir")
        expect_reject(lambda: generate_figures(ROOT, ROOT / "figures" / "sub"), "in-repo figures/sub")
        expect_reject(lambda: generate_figures(ROOT, ROOT / ".git"), "in-repo .git")
        expect_reject(lambda: generate_figures(ROOT, tmp_root / ".git"), "external .git component")
        ri.require(sentinel_file.read_bytes() == b"UNCHANGED\n", "sentinel modified")

        # 4. Existing hostile targets inside external dir: symlink, dir, FIFO, hardlink to protected repo file
        for kind in ("symlink", "dir", "fifo", "hardlink"):
            hdir = tmp_root / f"hostile_{kind}"
            hdir.mkdir()
            target = hdir / "fig1_halving_records.png"
            if kind == "symlink":
                os.symlink(sentinel_file, target)
            elif kind == "dir":
                target.mkdir()
            elif kind == "fifo":
                os.mkfifo(target)
            elif kind == "hardlink":
                os.link(ROOT / "README.md", target)
            expect_reject(lambda d=hdir: generate_figures(ROOT, d), f"hostile target {kind}")
            ri.require(not (hdir / "fig2_standout_witnesses.png").exists(), f"partial write on hostile {kind}")
            ri.require(sentinel_file.read_bytes() == b"UNCHANGED\n", f"sentinel altered on hostile {kind}")

        # 5. Mixed-case alias regeneration inside an isolated mini-repo copy (even after removing canonical PNG)
        mini_repo = tmp_root / "mini_repo"
        for sub in ("data", "figures", "witnesses"):
            (mini_repo / sub).mkdir(parents=True)
        shutil.copy2(ROOT / ".zenodo.json", mini_repo / ".zenodo.json")
        shutil.copy2(ROOT / "data" / "records.csv", mini_repo / "data" / "records.csv")
        shutil.copy2(ROOT / "witnesses" / "n96_h339.txt", mini_repo / "witnesses" / "n96_h339.txt")
        shutil.copy2(ROOT / "witnesses" / "n81_h450.txt", mini_repo / "witnesses" / "n81_h450.txt")
        generate_figures(mini_repo, mini_repo / "FIGURES", check_only=False)
        entries = sorted(os.listdir(mini_repo / "figures"))
        ri.require(
            entries == sorted(CANONICAL_FIG_NAMES),
            f"selftest: mixed-case canonical normalization failed: {entries}",
        )

        # 6. Pillow + structural PNG negative checks
        sig = b"\x89PNG\r\n\x1a\n"
        ihdr = _make_png_chunk(b"IHDR", struct.pack(">IIBBBBB", 2, 1, 8, 3, 0, 0, 0))
        plte = _make_png_chunk(b"PLTE", bytes([0, 0, 0, 255, 255, 255]))
        idat_oob = _make_png_chunk(b"IDAT", zlib.compress(bytes([0, 0, 7])))
        iend = _make_png_chunk(b"IEND", b"")
        expect_reject(
            lambda: ri.validate_png_bytes(sig + ihdr + plte + idat_oob + iend, "oob", check_pillow=True),
            "PNG out-of-bounds palette index",
        )
        ihdr_1bit = _make_png_chunk(b"IHDR", struct.pack(">IIBBBBB", 2, 1, 1, 3, 0, 0, 0))
        plte_too_big = _make_png_chunk(b"PLTE", bytes([0, 0, 0] * 3))
        idat_1bit = _make_png_chunk(b"IDAT", zlib.compress(bytes([0, 0])))
        expect_reject(
            lambda: ri.validate_png_bytes(sig + ihdr_1bit + plte_too_big + idat_1bit + iend, "plte_cap", check_pillow=True),
            "PLTE exceeding 3 * 2^bit_depth",
        )
    finally:
        shutil.rmtree(tmp_root)

    print("SELFTEST PASS: generate_figures.py")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Generate and validate publication figures for the 28 halving-line records."
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        default=None,
        help="Output directory (defaults to canonical figures/ inside the repository).",
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Run preflight, in-memory rendering, and full PNG validation without writing files.",
    )
    parser.add_argument(
        "--selftest",
        action="store_true",
        help="Run isolated self-tests for path safety, containment, PNG validation, and rendering.",
    )
    args = parser.parse_args(argv)

    try:
        if args.selftest:
            ri.require(args.output_dir is None and not args.check_only, "--selftest takes no other options")
            run_selftest()
            return
        generate_figures(ROOT, args.output_dir, check_only=args.check_only)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
