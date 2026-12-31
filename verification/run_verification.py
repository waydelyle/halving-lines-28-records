#!/usr/bin/env python3
"""End-to-end exact-integer verification suite for all 28 halving-line witnesses,
4 positive controls, 12 hostile negative controls, and post-semantic release integrity.

Runs both independent standalone verifiers (verification/verify_halving.py and
verification/verify_halving_dual.py) plus manifest SHA-256 checks, symmetry checks,
aggregate counts, structural PNG checks, .zenodo.json closed-schema/ORCID checks,
repository inventory checks, SHA256SUMS checks, and pinned immutable digest checks.

Usage:
  python3 verification/run_verification.py            (from any directory)
  python3 verification/run_verification.py --selftest (isolated negative/positive tests)
"""
from __future__ import annotations

import argparse
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

sys.dont_write_bytecode = True

_THIS_DIR = os.path.dirname(__file__) or "."
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

import release_integrity as ri  # noqa: E402

SCRIPT_PATH = ri.resolve_safe_path(__file__)
ROOT = SCRIPT_PATH.parent.parent

EXPECTED_TOTAL_POINTS = 2008
EXPECTED_TOTAL_PAIRS = 76749
EXPECTED_TOTAL_TRIPLES = 2040327
EXPECTED_TOTAL_HALVING = 7906
EXPECTED_ORDER3_COUNT = 22


def run_verifiers_on_bytes(
    verifiers: list[Path],
    payload: bytes,
    claim: int,
    work_dir: Path,
    tag: str,
) -> tuple[list[int], list[str]]:
    ri.require_int(claim, "claim")
    tmp_path = work_dir / f"{tag}.txt"
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(str(tmp_path), flags, 0o600)
    try:
        view = memoryview(payload)
        written = 0
        while written < len(payload):
            nbytes = os.write(fd, view[written:])
            ri.require(nbytes > 0, f"short write preparing temp witness {tag}")
            written += nbytes
    finally:
        os.close(fd)

    cmd_prefix = ri.python_subprocess_prefix()
    codes: list[int] = []
    outs: list[str] = []
    try:
        for verifier in verifiers:
            proc = subprocess.run(
                [*cmd_prefix, str(verifier), str(tmp_path), str(claim)],
                capture_output=True,
                text=True,
            )
            codes.append(proc.returncode)
            outs.append(proc.stdout.strip() or proc.stderr.strip())
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
    return codes, outs


def run_negative_case(
    verifiers: list[Path],
    payload: bytes,
    claim: int,
    label: str,
    work_dir: Path,
    idx: int,
) -> bool:
    codes, _ = run_verifiers_on_bytes(verifiers, payload, claim, work_dir, f"neg_{idx}")
    ok = all(c != 0 for c in codes)
    status = "PASS" if ok else "FAIL"
    print(f"[{status}] negative control: {label} (exit codes={codes})")
    return ok


def verify_repository(repo_root: Path) -> int:
    safe_root = ri.resolve_safe_path(repo_root)
    bytes_cache: dict[str, bytes] = {}
    failures = 0

    # Ensure standalone verifier scripts are regular non-symlink files and cache their bytes once
    verifier_rels = [
        "verification/verify_halving.py",
        "verification/verify_halving_dual.py",
    ]
    verifiers: list[Path] = []
    for vrel in verifier_rels:
        ri.get_repo_bytes(safe_root, vrel, bytes_cache)
        verifiers.append(ri.resolve_safe_path(safe_root / vrel))

    with tempfile.TemporaryDirectory(prefix="halving_verify_") as tmp_name:
        work_dir = ri.resolve_safe_path(tmp_name)

        # === 1. Mathematical / Semantic Verification FIRST ===
        records_raw = ri.get_repo_bytes(safe_root, "data/records.csv", bytes_cache)
        rows = ri.parse_records_csv(records_raw)
        ri.require(len(rows) == 28, f"expected 28 records in data/records.csv, found {len(rows)}")

        total_points = 0
        total_pairs = 0
        total_triples = 0
        total_halving = 0
        order3_count = 0

        print("=== 1. Witness Verification (28 integer point sets) ===")
        for idx, row in enumerate(rows):
            n = ri.require_int(row["n"], "record n")
            claim = ri.require_int(row["h"], "record halving_lines")
            wrel = row["witness_file"]
            expected_sha = row["sha256"]
            sym_label = row["sym"]

            wraw = ri.get_repo_bytes(safe_root, wrel, bytes_cache)
            actual_sha = ri.sha256_bytes(wraw)
            sha_ok = actual_sha == expected_sha
            pts = ri.parse_witness_points(wraw, wrel)
            n_ok = len(pts) == n
            is_order3 = ri.check_order3_symmetry(pts)
            sym_ok = (is_order3 and sym_label == "order 3") or (
                not is_order3 and sym_label == "none imposed"
            )
            if is_order3:
                order3_count += 1

            codes, outs = run_verifiers_on_bytes(verifiers, wraw, claim, work_dir, f"w_{idx}")
            ver_ok = all(c == 0 and "ACCEPT" in out for c, out in zip(codes, outs))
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

        totals_ok = (
            total_points == EXPECTED_TOTAL_POINTS
            and total_pairs == EXPECTED_TOTAL_PAIRS
            and total_triples == EXPECTED_TOTAL_TRIPLES
            and total_halving == EXPECTED_TOTAL_HALVING
            and order3_count == EXPECTED_ORDER3_COUNT
        )
        if not totals_ok:
            failures += 1
            print("[FAIL] aggregate witness totals mismatch")

        print(
            f"Witness totals: 28 sets, {total_points:,} points, {total_pairs:,} pairs, "
            f"{total_triples:,} general-position triples, {total_halving:,} halving lines, "
            f"{order3_count} order-3 symmetric."
        )

        # === 2. Positive Controls (4 known optima) ===
        print("\n=== 2. Positive Controls (4 known optima) ===")
        for idx, (crel, cn, ch) in enumerate(ri.POSITIVE_CONTROLS):
            craw = ri.get_repo_bytes(safe_root, crel, bytes_cache)
            pts = ri.parse_witness_points(craw, crel)
            codes, outs = run_verifiers_on_bytes(verifiers, craw, ch, work_dir, f"pos_{idx}")
            ok = len(pts) == cn and all(c == 0 and "ACCEPT" in out for c, out in zip(codes, outs))
            if not ok:
                failures += 1
            cname = Path(crel).name
            print(f"[{'PASS' if ok else 'FAIL'}] positive control {cname} (n={cn}, h={ch}, codes={codes})")

        # === 3. Hostile Negative Controls (12 mutations on n=34, h=84) ===
        print("\n=== 3. Hostile Negative Controls (12 mutations on n=34, h=84) ===")
        base_raw = ri.get_repo_bytes(safe_root, "witnesses/n34_h84.txt", bytes_cache)
        base_pts = ri.parse_witness_points(base_raw, "witnesses/n34_h84.txt")
        base_h = 84

        def fmt_bytes(points: list[tuple[int, int]]) -> bytes:
            return "".join(f"{x} {y}\n" for x, y in points).encode("utf-8")

        neg_cases: list[tuple[str, bytes, int]] = [
            ("inflated claim (85 instead of 84)", fmt_bytes(base_pts), base_h + 1),
            ("one point missing (33 points)", fmt_bytes(base_pts[:-1]), base_h),
            ("duplicate point (last replaced by point 0)", fmt_bytes(base_pts[:-1] + [base_pts[0]]), base_h),
            (
                "collinear triple (point 2 = 2*P1 - P0)",
                fmt_bytes(
                    base_pts[:2]
                    + [(2 * base_pts[1][0] - base_pts[0][0], 2 * base_pts[1][1] - base_pts[0][1])]
                    + base_pts[3:]
                ),
                base_h,
            ),
            (
                "64-bit-overflowing shift (+2^60 on x0, claim 84)",
                fmt_bytes([(base_pts[0][0] + (1 << 60), base_pts[0][1])] + base_pts[1:]),
                base_h,
            ),
            (
                "subtle coordinate shift (+128 on x5, max|coord|=3878306, drops h to 83)",
                fmt_bytes(base_pts[:5] + [(base_pts[5][0] + 128, base_pts[5][1])] + base_pts[6:]),
                base_h,
            ),
            (
                "non-integer coordinate syntax (1.0)",
                f"1.0 {base_pts[0][1]}\n".encode("utf-8") + fmt_bytes(base_pts[1:]),
                base_h,
            ),
            (
                "non-integer coordinate syntax (NaN)",
                f"NaN {base_pts[0][1]}\n".encode("utf-8") + fmt_bytes(base_pts[1:]),
                base_h,
            ),
            (
                "CRLF line endings",
                fmt_bytes(base_pts).replace(b"\n", b"\r\n"),
                base_h,
            ),
            (
                "UTF-8 BOM prefix",
                b"\xef\xbb\xbf" + fmt_bytes(base_pts),
                base_h,
            ),
            (
                "negative zero integer token (-0)",
                f"-0 {base_pts[0][1]}\n".encode("utf-8") + fmt_bytes(base_pts[1:]),
                base_h,
            ),
            (
                "missing trailing LF",
                fmt_bytes(base_pts)[:-1],
                base_h,
            ),
        ]

        for idx, (label, payload, claim) in enumerate(neg_cases):
            if not run_negative_case(verifiers, payload, claim, label, work_dir, idx):
                failures += 1

        # === 4. Structural PNG Validation (pure stdlib, from bytes_cache) ===
        print("\n=== 4. Shipped Figure PNG Validation ===")
        for fname in sorted(ri.CANONICAL_FIGURE_SHA256):
            frel = f"figures/{fname}"
            png_raw = ri.get_repo_bytes(safe_root, frel, bytes_cache)
            w, h = ri.validate_png_bytes(
                png_raw, frel, max_bytes=ri.MAX_PNG_BYTES, check_pillow=False
            )
            print(f"[PASS] {frel}: {len(png_raw):,} bytes ({w}x{h}) structural PNG OK")

    # Abort before post-semantic checks if any mathematical/semantic verification failed
    if failures > 0:
        print(f"\n=== Summary ===\nVERIFICATION FAILED: {failures} semantic check(s) failed.")
        return 1

    # === 5. Post-Semantic Release Integrity ===
    print("\n=== 5. Post-Semantic Release Integrity ===")
    zenodo_raw = ri.get_repo_bytes(safe_root, ".zenodo.json", bytes_cache)
    zenodo_doc = ri.validate_zenodo_json(zenodo_raw)
    print(
        f"[PASS] .zenodo.json closed schema + ORCID OK "
        f"(version={zenodo_doc['version']}, creator={zenodo_doc['creators'][0]['name']})"
    )

    inventory = ri.scan_repo_inventory(safe_root, bytes_cache)
    print(f"[PASS] repository inventory scan OK ({len(inventory)} tracked files, zero surplus/symlinks)")

    sums = ri.validate_sha256sums(safe_root, bytes_cache)
    print(f"[PASS] SHA256SUMS strict format, sort order, and {len(sums)} digests OK")

    ri.validate_immutable_digests(safe_root, bytes_cache)
    print(f"[PASS] pinned IMMUTABLE_RELEASE_SHA256 OK ({len(ri.IMMUTABLE_RELEASE_SHA256)} immutable files)")

    print(
        "\n=== Summary ===\n"
        "ALL VERIFICATION CHECKS PASSED (28/28 witnesses, 4/4 positive controls, "
        "12/12 negative controls, PNG integrity, .zenodo.json, inventory, SHA256SUMS, immutable pins)."
    )
    return 0


def _make_png_chunk(ctype: bytes, cdata: bytes) -> bytes:
    crc = zlib.crc32(ctype + cdata) & 0xFFFFFFFF
    return struct.pack(">I", len(cdata)) + ctype + cdata + struct.pack(">I", crc)


def run_selftest() -> None:
    def expect_value_error(fn, label: str) -> None:
        try:
            fn()
        except ValueError:
            return
        raise ValueError(f"selftest expected ValueError for: {label}")

    # 1. Bool rejection and strict int checks
    ri.require(ri.require_int(42, "ok") == 42, "require_int failed")
    expect_value_error(lambda: ri.require_int(True, "bool"), "bool rejected as int")
    expect_value_error(lambda: ri.require_number(False, "bool"), "bool rejected as number")
    expect_value_error(lambda: ri.parse_strict_int("-0", "neg0"), "-0 int rejected")
    expect_value_error(lambda: ri.parse_strict_int("+1", "plus"), "+1 int rejected")
    expect_value_error(lambda: ri.parse_strict_int("01", "lead0"), "01 int rejected")

    # 2. Strict UTF-8 LF-only decoder
    ri.require(ri.decode_strict_utf8_lf(b"abc\n", "ok") == "abc\n", "valid utf8 failed")
    for bad_label, bad_raw in (
        ("BOM", b"\xef\xbb\xbfabc\n"),
        ("NUL", b"a\x00b\n"),
        ("CR", b"abc\r\n"),
        ("VT", b"a\x0bb\n"),
        ("FF", b"a\x0cb\n"),
        ("NEL", "a\x85b\n".encode("utf-8")),
        ("LS", "a\u2028b\n".encode("utf-8")),
        ("PS", "a\u2029b\n".encode("utf-8")),
        ("no trailing LF", b"abc"),
    ):
        expect_value_error(lambda r=bad_raw: ri.decode_strict_utf8_lf(r, bad_label), bad_label)

    # 3. Single hooked JSON parser
    parsed = ri.loads_strict_json(b'{"a": 1, "b": 0.5}\n', "ok_json")
    ri.require(parsed == {"a": 1, "b": 0.5}, "valid json failed")
    for bad_label, bad_json in (
        ("duplicate key", b'{"a": 1, "a": 2}\n'),
        ("NaN", b'{"a": NaN}\n'),
        ("Infinity", b'{"a": Infinity}\n'),
        ("float overflow", b'{"a": 1e309}\n'),
        ("float underflow", b'{"a": 1e-400}\n'),
        ("negative zero int", b'{"a": -0}\n'),
        ("negative zero float", b'{"a": -0.0}\n'),
        ("escaped NUL", b'{"a": "\\u0000"}\n'),
        ("escaped CR", b'{"a": "\\r"}\n'),
        ("escaped U+2028", b'{"a": "\\u2028"}\n'),
        ("escaped surrogate", b'{"a": "\\ud800"}\n'),
    ):
        expect_value_error(lambda j=bad_json: ri.loads_strict_json(j, bad_label), bad_label)

    # 4. ORCID ISO 7064 MOD 11-2
    ri.require(ri.validate_orcid("0009-0002-3379-4540") == "0009-0002-3379-4540", "valid ORCID failed")
    ri.require(ri.validate_orcid("0000-0002-1825-0097") == "0000-0002-1825-0097", "valid ORCID 2 failed")
    expect_value_error(lambda: ri.validate_orcid("0009-0002-3379-4541"), "bad ORCID checksum")
    expect_value_error(lambda: ri.validate_orcid("\u0660009-0002-3379-4540"), "non-ASCII ORCID")

    # 5. Raw-component POSIX path resolution & .git validation & PNG structural checks
    tmp_dir = Path(tempfile.mkdtemp(prefix="run_verify_st_"))
    try:
        real_dir = tmp_dir / "real_dir"
        real_dir.mkdir()
        reg_file = real_dir / "file.txt"
        reg_file.write_bytes(b"hello\n")
        sym_dir = tmp_dir / "sym_dir"
        os.symlink(real_dir, sym_dir)
        sym_file = real_dir / "sym.txt"
        os.symlink(reg_file, sym_file)

        ri.resolve_safe_path(reg_file)
        expect_value_error(lambda: ri.resolve_safe_path(f"{sym_dir}/../real_dir"), "sym/../real_dir")
        expect_value_error(lambda: ri.resolve_safe_path(f"{reg_file}/../file.txt"), "file/../file.txt")
        expect_value_error(lambda: ri.resolve_safe_path(f"{reg_file}/."), "file/.")
        expect_value_error(lambda: ri.resolve_safe_path(f"{reg_file}/"), "file/")
        expect_value_error(lambda: ri.resolve_safe_path(sym_file), "symlink file")

        # Minimal valid .git directory
        gdir = tmp_dir / "repo_git" / ".git"
        (gdir / "objects" / "info").mkdir(parents=True)
        (gdir / "objects" / "pack").mkdir(parents=True)
        (gdir / "refs" / "heads").mkdir(parents=True)
        (gdir / "HEAD").write_bytes(b"ref: refs/heads/main\n")
        (gdir / "config").write_bytes(b"[core]\n\trepositoryformatversion = 0\n")
        (gdir / "refs" / "heads" / "main").write_bytes(b"0" * 40 + b"\n")
        ri.validate_git_dir(gdir)

        # Reject bad HEAD ref (.., .lock, leading dot, space)
        for bad_head in (
            b"ref: refs/heads/a..b\n",
            b"ref: refs/heads/main.lock\n",
            b"ref: refs/heads/.hidden\n",
            b"ref: refs/heads/trail.\n",
            b"ref: refs/heads/bad name\n",
            b"not-a-sha\n",
        ):
            (gdir / "HEAD").write_bytes(bad_head)
            expect_value_error(lambda: ri.validate_git_dir(gdir), f"bad HEAD {bad_head!r}")
        (gdir / "HEAD").write_bytes(b"ref: refs/heads/main\n")

        # Reject .py file inside .git
        evil_py = gdir / "hooks" / "evil.py"
        evil_py.parent.mkdir()
        evil_py.write_bytes(b"print(1)\n")
        expect_value_error(lambda: ri.validate_git_dir(gdir), ".py file inside .git")
        evil_py.unlink()

        # Reject disallowed .git top-level directory
        bad_top = gdir / "extra_dir"
        bad_top.mkdir()
        expect_value_error(lambda: ri.validate_git_dir(gdir), "disallowed top-level .git dir")
        bad_top.rmdir()

        # Reject bad object subdir
        bad_obj = gdir / "objects" / "zz"
        bad_obj.mkdir()
        expect_value_error(lambda: ri.validate_git_dir(gdir), "bad .git/objects subdir")
        bad_obj.rmdir()

        # PNG structural validation negative tests
        sig = b"\x89PNG\r\n\x1a\n"
        ihdr_idx = _make_png_chunk(b"IHDR", struct.pack(">IIBBBBB", 2, 1, 8, 3, 0, 0, 0))
        plte_2 = _make_png_chunk(b"PLTE", bytes([0, 0, 0, 255, 255, 255]))
        idat_ok = _make_png_chunk(b"IDAT", zlib.compress(bytes([0, 0, 1])))
        iend_ok = _make_png_chunk(b"IEND", b"")
        good_png = sig + ihdr_idx + plte_2 + idat_ok + iend_ok
        ri.require(ri.validate_png_bytes(good_png, "good") == (2, 1), "valid minimal PNG failed")

        # Unknown critical chunk
        bad_crit = sig + ihdr_idx + plte_2 + _make_png_chunk(b"FOOB", b"x") + idat_ok + iend_ok
        expect_value_error(lambda: ri.validate_png_bytes(bad_crit, "crit"), "unknown critical chunk")

        # PLTE on grayscale
        ihdr_gray = _make_png_chunk(b"IHDR", struct.pack(">IIBBBBB", 2, 1, 8, 0, 0, 0, 0))
        bad_plte_gray = sig + ihdr_gray + plte_2 + idat_ok + iend_ok
        expect_value_error(lambda: ri.validate_png_bytes(bad_plte_gray, "gray_plte"), "PLTE on grayscale")

        # Palette index out of bounds
        idat_oob = _make_png_chunk(b"IDAT", zlib.compress(bytes([0, 0, 5])))
        bad_oob = sig + ihdr_idx + plte_2 + idat_oob + iend_ok
        expect_value_error(lambda: ri.validate_png_bytes(bad_oob, "oob"), "palette index out of bounds")

        # Trailing bytes after IEND
        expect_value_error(lambda: ri.validate_png_bytes(good_png + b"\x00", "trail"), "trailing bytes after IEND")

        # Non-contiguous IDAT
        idat_part1 = _make_png_chunk(b"IDAT", zlib.compress(bytes([0, 0, 1]))[:4])
        idat_part2 = _make_png_chunk(b"IDAT", zlib.compress(bytes([0, 0, 1]))[4:])
        anc = _make_png_chunk(b"tEXt", b"k\x00v")
        bad_split = sig + ihdr_idx + plte_2 + idat_part1 + anc + idat_part2 + iend_ok
        expect_value_error(lambda: ri.validate_png_bytes(bad_split, "noncontig"), "non-contiguous IDAT")

        # Unused data after zlib stream
        idat_unused = _make_png_chunk(b"IDAT", zlib.compress(bytes([0, 0, 1])) + b"extra")
        bad_unused = sig + ihdr_idx + plte_2 + idat_unused + iend_ok
        expect_value_error(lambda: ri.validate_png_bytes(bad_unused, "unused"), "unused zlib data")
    finally:
        shutil.rmtree(tmp_dir)

    print("SELFTEST PASS: run_verification.py")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="End-to-end exact verification suite for the 28 halving-line records."
    )
    parser.add_argument(
        "--selftest",
        action="store_true",
        help="Run isolated self-tests for path, JSON, ORCID, .git, and PNG validators.",
    )
    args = parser.parse_args(argv)
    if args.selftest:
        run_selftest()
        sys.exit(0)
    try:
        rc = verify_repository(ROOT)
    except ValueError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        sys.exit(1)
    sys.exit(rc)


if __name__ == "__main__":
    main()
