#!/usr/bin/env python3
"""Standalone exact verifier for halving-line witnesses. Pure Python integers, standard library only.
Shares no code with the solver or with verify_halving_dual.py and uses a different algorithm.

usage:
  verify_halving.py FILE [CLAIM]   FILE holds one integer point "x y" per line.
  verify_halving.py --selftest     Run standalone positive and negative self-tests.

Definition (n even): a line through two points with exactly (n-2)/2 points strictly on each side.
Definition (n odd):  a line through two points with (n-3)/2 and (n-1)/2 points strictly on its two sides.
General position (no three points collinear, all points distinct) is required and checked.

Method A: every one of the C(n,3) triples is tested with an integer determinant; side counts come from the signs.
Method B: rotational angular scan. Around each point the directions are sorted exactly by half plane and cross
          product, and the count left of each directed line is found by a two-pointer scan.
Both methods must agree on the count for every pair, otherwise the file is rejected."""
from __future__ import annotations

import os
import re
import shutil
import stat
import sys
import tempfile
from functools import cmp_to_key
from itertools import combinations
from pathlib import Path

MAX_WITNESS_BYTES = 16 * 1024 * 1024
INT_TOKEN_RE = re.compile(r"^(?:0|-?[1-9][0-9]*)$", re.ASCII)
NONNEG_INT_RE = re.compile(r"^(?:0|[1-9][0-9]*)$", re.ASCII)
FORBIDDEN_CHARS = (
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


def require(condition: object, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _lstat_component(path_str: str, raw_input: str) -> os.stat_result:
    try:
        return os.lstat(path_str)
    except OSError as exc:
        raise ValueError(f"cannot lstat {path_str!r} from {raw_input!r}: {exc}") from exc


def resolve_safe_path(raw_path: str | os.PathLike[str]) -> Path:
    """Walk raw POSIX path components before any lexical collapsing."""
    raw = os.fspath(raw_path)
    require(type(raw) is str and len(raw) > 0, "REJECT: empty path")
    require("\x00" not in raw, "REJECT: NUL byte in path")
    require(not raw.startswith("//"), f"REJECT: leading double slash in path {raw!r}")
    trailing_slash = raw.endswith("/") and raw != "/"

    if raw.startswith("/"):
        root_st = _lstat_component("/", raw)
        require(
            not stat.S_ISLNK(root_st.st_mode) and stat.S_ISDIR(root_st.st_mode),
            "REJECT: root '/' is not a real directory",
        )
        stack: list[str] = []
        parts = [p for p in raw.split("/") if p != ""]
        at_root = True
    else:
        base = resolve_safe_path(os.getcwd())
        base_st = _lstat_component(str(base), raw)
        require(
            not stat.S_ISLNK(base_st.st_mode) and stat.S_ISDIR(base_st.st_mode),
            "REJECT: cwd is not a real directory",
        )
        stack = [p for p in str(base).split("/") if p != ""]
        parts = [p for p in raw.split("/") if p != ""]
        at_root = False

    def join_stack(stk: list[str]) -> str:
        return "/" + "/".join(stk) if stk else "/"

    for idx, part in enumerate(parts):
        cur = join_stack(stack)
        cur_st = _lstat_component(cur, raw)
        require(
            not stat.S_ISLNK(cur_st.st_mode) and stat.S_ISDIR(cur_st.st_mode),
            f"REJECT: non-directory step at {cur!r}",
        )
        if part == ".":
            continue
        if part == "..":
            if stack:
                stack.pop()
            continue

        if (
            at_root
            and idx == 0
            and len(stack) == 0
            and sys.platform == "darwin"
            and part in ("tmp", "var", "etc")
        ):
            top = "/" + part
            top_st = _lstat_component(top, raw)
            if stat.S_ISLNK(top_st.st_mode):
                target = os.readlink(top)
                require(
                    target in (f"private/{part}", f"/private/{part}"),
                    f"REJECT: unexpected macOS symlink {top!r} -> {target!r}",
                )
                for pdir in ("/private", f"/private/{part}"):
                    pst = _lstat_component(pdir, raw)
                    require(
                        not stat.S_ISLNK(pst.st_mode) and stat.S_ISDIR(pst.st_mode),
                        f"REJECT: {pdir} is not a real directory",
                    )
                stack = ["private", part]
                continue

        cand = join_stack(stack + [part])
        st = _lstat_component(cand, raw)
        require(not stat.S_ISLNK(st.st_mode), f"REJECT: symlink component {cand!r}")
        stack.append(part)

    resolved = join_stack(stack)
    if trailing_slash:
        fst = _lstat_component(resolved, raw)
        require(
            not stat.S_ISLNK(fst.st_mode) and stat.S_ISDIR(fst.st_mode),
            f"REJECT: trailing slash on non-directory {raw!r}",
        )
    return Path(resolved)


def read_strict_text(path: str | os.PathLike[str]) -> str:
    safe_path = resolve_safe_path(path)
    try:
        lst = os.lstat(str(safe_path))
    except OSError as exc:
        raise ValueError(f"REJECT: cannot stat {safe_path}: {exc}") from exc
    require(not stat.S_ISLNK(lst.st_mode) and stat.S_ISREG(lst.st_mode), f"REJECT: not a regular file: {safe_path}")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(str(safe_path), flags)
    except OSError as exc:
        raise ValueError(f"REJECT: cannot open {safe_path}: {exc}") from exc
    try:
        st = os.fstat(fd)
        require(stat.S_ISREG(st.st_mode), f"REJECT: not a regular file: {safe_path}")
        require(st.st_size <= MAX_WITNESS_BYTES, f"REJECT: file too large: {safe_path}")
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            total += len(chunk)
            require(total <= MAX_WITNESS_BYTES, f"REJECT: file grew too large: {safe_path}")
            chunks.append(chunk)
        raw = b"".join(chunks)
    finally:
        os.close(fd)

    require(not raw.startswith(b"\xef\xbb\xbf"), "REJECT: UTF-8 BOM forbidden")
    require(b"\x00" not in raw, "REJECT: NUL byte forbidden")
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError(f"REJECT: invalid UTF-8: {exc}") from exc
    for ch in FORBIDDEN_CHARS:
        require(ch not in text, f"REJECT: forbidden character U+{ord(ch):04X}")
    for ch in text:
        code = ord(ch)
        require(not (0xD800 <= code <= 0xDFFF), f"REJECT: unpaired surrogate U+{code:04X}")
    require(len(text) > 0 and text.endswith("\n"), "REJECT: missing trailing LF")
    return text


def parse_strict_int(token: str, label: str) -> int:
    require(type(token) is str and bool(INT_TOKEN_RE.fullmatch(token)), f"REJECT: invalid integer {token!r} at {label}")
    return int(token)


def load(path: str | os.PathLike[str]) -> list[tuple[int, int]]:
    text = read_strict_text(path)
    pts: list[tuple[int, int]] = []
    for no, line in enumerate(text[:-1].split("\n"), start=1):
        s = line.split("#", 1)[0].split()
        if not s:
            continue
        require(len(s) == 2, f"REJECT: line {no} does not hold two integers")
        x = parse_strict_int(s[0], f"line {no} x")
        y = parse_strict_int(s[1], f"line {no} y")
        pts.append((x, y))
    return pts


def method_a(points: list[tuple[int, int]]) -> tuple[dict[tuple[int, int], int], int]:
    n = len(points)
    left = {(i, j): 0 for i, j in combinations(range(n), 2)}
    mind: int | None = None
    for i, j, k in combinations(range(n), 3):
        (a, b), (c, d), (e, f) = points[i], points[j], points[k]
        det = a * (d - f) + c * (f - b) + e * (b - d)
        require(det != 0, f"REJECT: points {i},{j},{k} are collinear")
        ad = abs(det)
        if mind is None or ad < mind:
            mind = ad
        if det > 0:
            left[i, j] += 1
            left[j, k] += 1
        else:
            left[i, k] += 1
    require(mind is not None, "REJECT: no triples evaluated")
    return left, mind


def method_b(points: list[tuple[int, int]]) -> dict[tuple[int, int], int]:
    n = len(points)
    out: dict[tuple[int, int], int] = {}
    for i, (x, y) in enumerate(points):
        vecs = [(p - x, q - y, j) for j, (p, q) in enumerate(points) if j != i]

        def half(v: tuple[int, int, int]) -> int:
            return 0 if v[1] > 0 or (v[1] == 0 and v[0] > 0) else 1

        def cmp(u: tuple[int, int, int], v: tuple[int, int, int]) -> int:
            hu = half(u)
            hv = half(v)
            if hu != hv:
                return hu - hv
            cross = u[0] * v[1] - u[1] * v[0]
            return -1 if cross > 0 else 1 if cross < 0 else 0

        vecs.sort(key=cmp_to_key(cmp))
        m = len(vecs)
        end = 0
        for start in range(m):
            if end < start:
                end = start
            while end + 1 < start + m:
                w = vecs[(end + 1) % m]
                if vecs[start][0] * w[1] - vecs[start][1] * w[0] > 0:
                    end += 1
                else:
                    break
            if i < vecs[start][2]:
                out[i, vecs[start][2]] = end - start
    return out


def verify_file(path: str | os.PathLike[str], claim: int | None = None) -> tuple[int, int, int, int]:
    if claim is not None:
        require(type(claim) is int and claim >= 0, "REJECT: claim must be a non-negative int")
    points = load(path)
    n = len(points)
    require(n >= 4, "REJECT: too few points")
    require(len(set(points)) == n, "REJECT: repeated point")
    counts_a, mind = method_a(points)
    counts_b = method_b(points)
    require(counts_a == counts_b, "REJECT: the two counting methods disagree")
    want = {(n - 2) // 2} if n % 2 == 0 else {(n - 3) // 2, (n - 1) // 2}
    h = sum(v in want for v in counts_a.values())
    max_coord = max(abs(c) for p in points for c in p)
    if claim is not None:
        require(h == claim, f"REJECT: claimed {claim}, found {h}")
    return n, h, mind, max_coord


def run_selftest() -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix="verify_halving_st_"))
    try:
        # 4 points in convex position (square): 2 halving diagonals
        valid = tmp_dir / "square.txt"
        valid.write_bytes(b"0 0\n3 1\n2 4\n-1 3\n")
        n, h, mind, _ = verify_file(valid, 2)
        require(n == 4 and h == 2 and mind > 0, "selftest: valid square failed")

        # 5 points in general position (convex pentagon): 5 halving lines
        pent = tmp_dir / "pent.txt"
        pent.write_bytes(b"0 0\n4 0\n5 3\n2 6\n-1 3\n")
        n5, h5, _, _ = verify_file(pent, 5)
        require(n5 == 5 and h5 == 5, "selftest: valid pentagon failed")

        def expect_reject(fn, label: str) -> None:
            try:
                fn()
            except ValueError:
                return
            raise ValueError(f"selftest: expected rejection for {label}")

        # Wrong claim
        expect_reject(lambda: verify_file(valid, 3), "wrong claim")
        # Bool claim
        expect_reject(lambda: verify_file(valid, True), "bool claim")
        # Collinear triple
        col = tmp_dir / "col.txt"
        col.write_bytes(b"0 0\n1 1\n2 2\n0 3\n")
        expect_reject(lambda: verify_file(col, 2), "collinear triple")
        # Duplicate point
        dup = tmp_dir / "dup.txt"
        dup.write_bytes(b"0 0\n0 0\n2 4\n-1 3\n")
        expect_reject(lambda: verify_file(dup, 2), "duplicate point")
        # CRLF
        crlf = tmp_dir / "crlf.txt"
        crlf.write_bytes(b"0 0\r\n3 1\r\n2 4\r\n-1 3\r\n")
        expect_reject(lambda: verify_file(crlf, 2), "CRLF line endings")
        # BOM
        bom = tmp_dir / "bom.txt"
        bom.write_bytes(b"\xef\xbb\xbf0 0\n3 1\n2 4\n-1 3\n")
        expect_reject(lambda: verify_file(bom, 2), "UTF-8 BOM")
        # Negative zero token
        negz = tmp_dir / "negz.txt"
        negz.write_bytes(b"-0 0\n3 1\n2 4\n-1 3\n")
        expect_reject(lambda: verify_file(negz, 2), "negative zero token")
        # Missing trailing LF
        nolf = tmp_dir / "nolf.txt"
        nolf.write_bytes(b"0 0\n3 1\n2 4\n-1 3")
        expect_reject(lambda: verify_file(nolf, 2), "missing trailing LF")
        # Symlink witness
        sym = tmp_dir / "sym.txt"
        os.symlink(valid, sym)
        expect_reject(lambda: verify_file(sym, 2), "symlink file")
        # file/../square.txt traversal
        expect_reject(lambda: verify_file(f"{valid}/../square.txt", 2), "file/.. traversal")
        # symdir/../square.txt traversal
        symdir = tmp_dir / "symdir"
        os.symlink(tmp_dir, symdir)
        expect_reject(lambda: verify_file(f"{symdir}/../square.txt", 2), "symdir/.. traversal")
    finally:
        shutil.rmtree(tmp_dir)
    print("SELFTEST PASS: verify_halving.py")


def main(argv: list[str] | None = None) -> None:
    args = sys.argv[1:] if argv is None else list(argv)
    if args == ["--selftest"]:
        run_selftest()
        return
    if len(args) not in (1, 2) or args[0].startswith("-"):
        raise SystemExit("REJECT: usage: verify_halving.py FILE [CLAIM] | --selftest")
    claim: int | None = None
    if len(args) == 2:
        if not NONNEG_INT_RE.fullmatch(args[1]):
            raise SystemExit(f"REJECT: invalid claim integer {args[1]!r}")
        claim = int(args[1])
    try:
        n, h, mind, max_coord = verify_file(args[0], claim)
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    triples = n * (n - 1) * (n - 2) // 6
    print(
        f"n={n} general position OK, C(n,3)={triples} determinants nonzero, "
        f"min |det|={mind}, max |coordinate|={max_coord}"
    )
    print(f"halving lines = {h}")
    print("ACCEPT")


if __name__ == "__main__":
    main()
