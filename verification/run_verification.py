#!/usr/bin/env python3
"""End-to-end exact-integer verification suite for all 28 halving-line witnesses,
4 positive controls, and 8 hostile negative controls.

Runs both independent standalone verifiers (verification/verify_halving.py and
verification/verify_halving_dual.py) plus direct manifest SHA-256 checks,
symmetry checks, and aggregate counts across all 28 witnesses.

Usage: python3 verification/run_verification.py   (from the repository root)
"""
import csv
import hashlib
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERIFIERS = [
    ROOT / "verification" / "verify_halving.py",
    ROOT / "verification" / "verify_halving_dual.py",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_points(path: Path):
    pts = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            tokens = line.split("#")[0].split()
            if tokens:
                pts.append((int(tokens[0]), int(tokens[1])))
    return pts


def check_order3_symmetry(pts) -> bool:
    s = set(pts)
    return all((-y, x - y) in s for x, y in pts)


def run_verifiers_on_file(path: Path, claim: int):
    outs = []
    codes = []
    for verifier in VERIFIERS:
        proc = subprocess.run(
            [sys.executable, str(verifier), str(path), str(claim)],
            capture_output=True,
            text=True,
        )
        codes.append(proc.returncode)
        outs.append(proc.stdout.strip() or proc.stderr.strip())
    return codes, outs


def run_negative_case(text_payload: str, claim: int, label: str) -> bool:
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tmp:
        tmp.write(text_payload)
        tmp_path = Path(tmp.name)
    try:
        codes, _ = run_verifiers_on_file(tmp_path, claim)
    finally:
        os.unlink(tmp_path)
    ok = all(c != 0 for c in codes)
    status = "PASS" if ok else "FAIL"
    print(f"[{status}] negative control: {label} (exit codes={codes})")
    return ok


def main():
    failures = 0

    # 1. Verify all 28 witnesses against data/records.csv
    records_path = ROOT / "data" / "records.csv"
    with records_path.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))

    if len(rows) != 28:
        print(f"[FAIL] expected 28 records in data/records.csv, found {len(rows)}")
        sys.exit(1)

    total_points = 0
    total_pairs = 0
    total_triples = 0
    total_halving = 0
    order3_count = 0

    print("=== 1. Witness Verification (28 integer point sets) ===")
    for row in rows:
        n = int(row["n"])
        claim = int(row["halving_lines"])
        wpath = ROOT / row["witness_file"]
        expected_sha = row["sha256"].strip()
        sym_label = row["symmetry"].strip()

        actual_sha = sha256_file(wpath)
        sha_ok = actual_sha == expected_sha
        pts = load_points(wpath)
        n_ok = len(pts) == n
        is_order3 = check_order3_symmetry(pts)
        sym_ok = (is_order3 and sym_label == "order 3") or (
            not is_order3 and sym_label == "none imposed"
        )
        if is_order3:
            order3_count += 1

        codes, outs = run_verifiers_on_file(wpath, claim)
        ver_ok = all(c == 0 for c in codes)
        ok = sha_ok and n_ok and sym_ok and ver_ok
        if not ok:
            failures += 1

        pairs = n * (n - 1) // 2
        triples = n * (n - 1) * (n - 2) // 6
        total_points += n
        total_pairs += pairs
        total_triples += triples
        total_halving += claim

        print(
            f"[{'PASS' if ok else 'FAIL'}] n={n:3d} ({row['parity']:4s}) "
            f"h={claim:3d} C(n,3)={triples:6d} sha={'OK' if sha_ok else 'MISMATCH'} "
            f"sym={'order3' if is_order3 else 'none  '} verifiers={codes}"
        )

    print(
        f"Witness totals: 28 sets, {total_points:,} points, {total_pairs:,} pairs, "
        f"{total_triples:,} general-position triples, {total_halving:,} halving lines, "
        f"{order3_count} order-3 symmetric."
    )

    # 2. Verify all 4 positive controls
    print("\n=== 2. Positive Controls (4 known optima) ===")
    controls_dir = ROOT / "witnesses" / "controls"
    control_files = sorted(controls_dir.glob("positive_*.txt"))
    if len(control_files) != 4:
        print(f"[FAIL] expected 4 positive controls, found {len(control_files)}")
        failures += 1
    for cpath in control_files:
        m = re.search(r"positive_n(\d+)_h(\d+)\.txt$", cpath.name)
        assert m is not None
        cn, ch = int(m.group(1)), int(m.group(2))
        pts = load_points(cpath)
        codes, _ = run_verifiers_on_file(cpath, ch)
        ok = len(pts) == cn and all(c == 0 for c in codes)
        if not ok:
            failures += 1
        print(f"[{'PASS' if ok else 'FAIL'}] positive control {cpath.name} (n={cn}, h={ch}, codes={codes})")

    # 3. Hostile negative controls (8 mutations on n=34, h=84)
    print("\n=== 3. Hostile Negative Controls (8 mutations on n=34, h=84) ===")
    base_pts = load_points(ROOT / "witnesses" / "n34_h84.txt")
    base_h = 84

    def fmt(pts):
        return "".join(f"{x} {y}\n" for x, y in pts)

    neg_cases = [
        ("inflated claim (85 instead of 84)", fmt(base_pts), base_h + 1),
        ("one point missing (33 points)", fmt(base_pts[:-1]), base_h),
        ("duplicate point (last replaced by point 0)", fmt(base_pts[:-1] + [base_pts[0]]), base_h),
        (
            "collinear triple (point 2 = 2*P1 - P0)",
            fmt(
                base_pts[:2]
                + [(2 * base_pts[1][0] - base_pts[0][0], 2 * base_pts[1][1] - base_pts[0][1])]
                + base_pts[3:]
            ),
            base_h,
        ),
        (
            "64-bit-overflowing shift (+2^60 on x0, claim 84)",
            fmt([(base_pts[0][0] + (1 << 60), base_pts[0][1])] + base_pts[1:]),
            base_h,
        ),
        (
            "subtle coordinate shift (+128 on x5, max|coord|=3878306, drops h to 83)",
            fmt(base_pts[:5] + [(base_pts[5][0] + 128, base_pts[5][1])] + base_pts[6:]),
            base_h,
        ),
        (
            "non-integer coordinate syntax (1.0)",
            f"1.0 {base_pts[0][1]}\n" + fmt(base_pts[1:]),
            base_h,
        ),
        (
            "non-integer coordinate syntax (NaN)",
            f"NaN {base_pts[0][1]}\n" + fmt(base_pts[1:]),
            base_h,
        ),
    ]

    for label, payload, claim in neg_cases:
        if not run_negative_case(payload, claim, label):
            failures += 1

    print("\n=== Summary ===")
    if failures == 0:
        print("ALL VERIFICATION CHECKS PASSED (28/28 witnesses, 4/4 positive controls, 8/8 negative controls).")
        sys.exit(0)
    else:
        print(f"VERIFICATION FAILED: {failures} check(s) failed.")
        sys.exit(1)


if __name__ == "__main__":
    main()
