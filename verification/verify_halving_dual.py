#!/usr/bin/env python3
"""Second standalone verifier for halving-line witnesses, by duality. Pure Python, exact rational arithmetic,
standard library only. Shares no code with the solver or with verify_halving.py.

usage:
  verify_halving_dual.py FILE [CLAIM]
  verify_halving_dual.py --selftest

Point (a,b) is mapped to the line y = a x - b. Points i,j (distinct abscissae) are collinear with k exactly when
the dual crossing of lines i,j lies on dual line k, and k is above/below the primal line exactly when the crossing
is above/below dual line k. Traversing x from minus infinity to plus infinity gives a sequence of adjacent swaps
of the vertical order; the crossing of i and j has halving type exactly when the swap happens in the middle
position(s). Points are first sheared so that no two share an abscissa.
Rejects: repeated points, a triple crossing (three collinear points), a swap that is not between neighbours."""
from __future__ import annotations

import os
import re
import shutil
import stat
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

MAX_INPUT_BYTES = 16 * 1024 * 1024
DEC_INT_RE = re.compile(r"^(?:0|-?[1-9][0-9]*)$", re.ASCII)
DEC_UINT_RE = re.compile(r"^(?:0|[1-9][0-9]*)$", re.ASCII)
DISALLOWED_CONTROL = (
    "\x00",
    "\r",
    "\x0b",
    "\x0c",
    "\x1c",
    "\x1d",
    "\x1e",
    "\x85",
    "\u2028",
    "\u2029",
    "\ufeff",
)


def require(cond: object, msg: str) -> None:
    if not cond:
        raise ValueError(msg)


def _stat_no_follow(path_s: str, orig: str) -> os.stat_result:
    try:
        return os.lstat(path_s)
    except OSError as exc:
        raise ValueError(f"REJECT: lstat failed for {path_s!r} ({orig!r}): {exc}") from exc


def resolve_safe_path(raw_path: str | os.PathLike[str]) -> Path:
    """Resolve POSIX path walking raw components before any lexical collapsing."""
    raw = os.fspath(raw_path)
    require(type(raw) is str and len(raw) > 0, "REJECT: path must be non-empty string")
    require("\x00" not in raw, "REJECT: path contains NUL")
    require(not raw.startswith("//"), f"REJECT: ambiguous leading '//' in {raw!r}")
    ends_slash = raw.endswith("/") and raw != "/"

    if raw.startswith("/"):
        rst = _stat_no_follow("/", raw)
        require(not stat.S_ISLNK(rst.st_mode) and stat.S_ISDIR(rst.st_mode), "REJECT: bad '/'")
        acc: list[str] = []
        segs = [s for s in raw.split("/") if s != ""]
        from_root = True
    else:
        cwd_safe = resolve_safe_path(os.getcwd())
        cst = _stat_no_follow(str(cwd_safe), raw)
        require(not stat.S_ISLNK(cst.st_mode) and stat.S_ISDIR(cst.st_mode), "REJECT: bad cwd")
        acc = [s for s in str(cwd_safe).split("/") if s != ""]
        segs = [s for s in raw.split("/") if s != ""]
        from_root = False

    def build(items: list[str]) -> str:
        return "/" + "/".join(items) if items else "/"

    for pos_idx, seg in enumerate(segs):
        cur = build(acc)
        cur_st = _stat_no_follow(cur, raw)
        require(
            not stat.S_ISLNK(cur_st.st_mode) and stat.S_ISDIR(cur_st.st_mode),
            f"REJECT: cannot step through non-directory {cur!r}",
        )
        if seg == ".":
            continue
        if seg == "..":
            if acc:
                acc.pop()
            continue

        if (
            from_root
            and pos_idx == 0
            and len(acc) == 0
            and sys.platform == "darwin"
            and seg in ("tmp", "var", "etc")
        ):
            lead = "/" + seg
            lst = _stat_no_follow(lead, raw)
            if stat.S_ISLNK(lst.st_mode):
                lnk = os.readlink(lead)
                require(lnk in (f"private/{seg}", f"/private/{seg}"), f"REJECT: bad OS symlink {lead!r}")
                for check_dir in ("/private", f"/private/{seg}"):
                    dst = _stat_no_follow(check_dir, raw)
                    require(
                        not stat.S_ISLNK(dst.st_mode) and stat.S_ISDIR(dst.st_mode),
                        f"REJECT: {check_dir} not a directory",
                    )
                acc = ["private", seg]
                continue

        nxt = build(acc + [seg])
        nst = _stat_no_follow(nxt, raw)
        require(not stat.S_ISLNK(nst.st_mode), f"REJECT: symlink rejected at {nxt!r}")
        acc.append(seg)

    final_s = build(acc)
    if ends_slash:
        fst = _stat_no_follow(final_s, raw)
        require(
            not stat.S_ISLNK(fst.st_mode) and stat.S_ISDIR(fst.st_mode),
            f"REJECT: trailing slash on non-directory {raw!r}",
        )
    return Path(final_s)


def read_witness_points(path: str | os.PathLike[str]) -> list[tuple[int, int]]:
    safe_p = resolve_safe_path(path)
    try:
        lst = os.lstat(str(safe_p))
    except OSError as exc:
        raise ValueError(f"REJECT: stat failed for {safe_p}: {exc}") from exc
    require(not stat.S_ISLNK(lst.st_mode) and stat.S_ISREG(lst.st_mode), f"REJECT: not a regular file: {safe_p}")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(str(safe_p), flags)
    except OSError as exc:
        raise ValueError(f"REJECT: open failed for {safe_p}: {exc}") from exc
    try:
        st = os.fstat(fd)
        require(stat.S_ISREG(st.st_mode), f"REJECT: not a regular file: {safe_p}")
        require(st.st_size <= MAX_INPUT_BYTES, f"REJECT: witness exceeds size cap: {safe_p}")
        buf = bytearray()
        while True:
            part = os.read(fd, 65536)
            if not part:
                break
            buf.extend(part)
            require(len(buf) <= MAX_INPUT_BYTES, f"REJECT: witness grew past size cap: {safe_p}")
        raw = bytes(buf)
    finally:
        os.close(fd)

    require(not raw.startswith(b"\xef\xbb\xbf"), "REJECT: UTF-8 BOM not permitted")
    require(b"\x00" not in raw, "REJECT: NUL byte not permitted")
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError(f"REJECT: invalid UTF-8 input: {exc}") from exc
    for bad in DISALLOWED_CONTROL:
        require(bad not in text, f"REJECT: forbidden character U+{ord(bad):04X}")
    for ch in text:
        cp = ord(ch)
        require(not (0xD800 <= cp <= 0xDFFF), f"REJECT: unpaired UTF-16 surrogate U+{cp:04X}")
    require(len(text) > 0 and text.endswith("\n"), "REJECT: missing trailing LF")

    pts: list[tuple[int, int]] = []
    for lineno, ln in enumerate(text[:-1].split("\n"), start=1):
        toks = ln.split("#", 1)[0].split()
        if not toks:
            continue
        require(len(toks) == 2, f"REJECT: line {lineno} must contain exactly 2 integers")
        require(bool(DEC_INT_RE.fullmatch(toks[0])), f"REJECT: line {lineno} bad x {toks[0]!r}")
        require(bool(DEC_INT_RE.fullmatch(toks[1])), f"REJECT: line {lineno} bad y {toks[1]!r}")
        pts.append((int(toks[0]), int(toks[1])))
    return pts


def verify_dual(path: str | os.PathLike[str], claim: int | None = None) -> tuple[int, int, int]:
    if claim is not None:
        require(type(claim) is int and claim >= 0, "REJECT: claim must be a non-negative int")
    pts = read_witness_points(path)
    n = len(pts)
    require(n >= 4 and len(set(pts)) == n, "REJECT: repeated point or too few points")

    shear_k = 2 * max(abs(b) for _, b in pts) + 1
    sheared = [(shear_k * a + b, b) for a, b in pts]
    require(len({a for a, _ in sheared}) == n, "REJECT: shear failed")

    events: list[tuple[Fraction, int, int]] = []
    for i in range(n):
        for j in range(i):
            events.append((Fraction(sheared[i][1] - sheared[j][1], sheared[i][0] - sheared[j][0]), i, j))
    events.sort()

    order = sorted(range(n), key=lambda idx: -sheared[idx][0])
    pos = [0] * n
    for rank, idx in enumerate(order):
        pos[idx] = rank

    counts = [0] * (n - 1)
    start = 0
    while start < len(events):
        end = start
        while end < len(events) and events[end][0] == events[start][0]:
            end += 1
        seen: set[int] = set()
        for _, i, j in events[start:end]:
            require(
                i not in seen and j not in seen,
                f"REJECT: three collinear points at slope {events[start][0]}",
            )
            seen.add(i)
            seen.add(j)
            require(abs(pos[i] - pos[j]) == 1, "REJECT: swap between non neighbours")
            counts[min(pos[i], pos[j])] += 1
            order[pos[i]], order[pos[j]] = j, i
            pos[i], pos[j] = pos[j], pos[i]
        start = end

    require(
        order == sorted(range(n), key=lambda idx: sheared[idx][0]),
        "REJECT: final order is not the reversal",
    )
    h = counts[n // 2 - 1] if n % 2 == 0 else counts[(n - 3) // 2] + counts[(n - 1) // 2]
    if claim is not None:
        require(h == claim, f"REJECT: claimed {claim}, found {h}")
    return n, h, len(events)


def run_selftest() -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix="verify_dual_st_"))
    try:
        sq = tmp_dir / "sq.txt"
        sq.write_bytes(b"0 0\n3 1\n2 4\n-1 3\n")
        n, h, swaps = verify_dual(sq, 2)
        require(n == 4 and h == 2 and swaps == 6, "selftest: valid square failed")

        pent = tmp_dir / "pent.txt"
        pent.write_bytes(b"0 0\n4 0\n5 3\n2 6\n-1 3\n")
        n5, h5, swaps5 = verify_dual(pent, 5)
        require(n5 == 5 and h5 == 5 and swaps5 == 10, "selftest: valid pentagon failed")

        def must_fail(fn, desc: str) -> None:
            try:
                fn()
            except ValueError:
                return
            raise ValueError(f"selftest: expected rejection for {desc}")

        must_fail(lambda: verify_dual(sq, 1), "wrong claim")
        must_fail(lambda: verify_dual(sq, False), "bool claim")

        col = tmp_dir / "col.txt"
        col.write_bytes(b"0 0\n2 2\n4 4\n1 5\n")
        must_fail(lambda: verify_dual(col, 2), "collinear points")

        dup = tmp_dir / "dup.txt"
        dup.write_bytes(b"0 0\n0 0\n2 4\n-1 3\n")
        must_fail(lambda: verify_dual(dup, 2), "duplicate point")

        crlf = tmp_dir / "crlf.txt"
        crlf.write_bytes(b"0 0\r\n3 1\r\n2 4\r\n-1 3\r\n")
        must_fail(lambda: verify_dual(crlf, 2), "CRLF")

        bom = tmp_dir / "bom.txt"
        bom.write_bytes(b"\xef\xbb\xbf0 0\n3 1\n2 4\n-1 3\n")
        must_fail(lambda: verify_dual(bom, 2), "BOM")

        negz = tmp_dir / "negz.txt"
        negz.write_bytes(b"0 -0\n3 1\n2 4\n-1 3\n")
        must_fail(lambda: verify_dual(negz, 2), "-0 coordinate")

        nolf = tmp_dir / "nolf.txt"
        nolf.write_bytes(b"0 0\n3 1\n2 4\n-1 3")
        must_fail(lambda: verify_dual(nolf, 2), "missing trailing LF")

        sym = tmp_dir / "sym.txt"
        os.symlink(sq, sym)
        must_fail(lambda: verify_dual(sym, 2), "symlink input")
        must_fail(lambda: verify_dual(f"{sq}/.", 2), "file/. traversal")
    finally:
        shutil.rmtree(tmp_dir)
    print("SELFTEST PASS: verify_halving_dual.py")


def main(argv: list[str] | None = None) -> None:
    args = sys.argv[1:] if argv is None else list(argv)
    if args == ["--selftest"]:
        run_selftest()
        return
    if len(args) not in (1, 2) or args[0].startswith("-"):
        raise SystemExit("REJECT: usage: verify_halving_dual.py FILE [CLAIM] | --selftest")
    claim: int | None = None
    if len(args) == 2:
        if not DEC_UINT_RE.fullmatch(args[1]):
            raise SystemExit(f"REJECT: invalid claim integer {args[1]!r}")
        claim = int(args[1])
    try:
        n, h, swaps = verify_dual(args[0], claim)
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    print(f"n={n} dual traversal: {swaps} swaps, reversal reached, no triple crossing")
    print(f"halving lines = {h}")
    print("ACCEPT")


if __name__ == "__main__":
    main()
