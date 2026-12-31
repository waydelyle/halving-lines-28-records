#!/usr/bin/env python3
"""Shared strict I/O, path safety, release integrity, and PNG validation helpers.

Standard library only (Pillow is imported lazily only when requested by callers).
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import os
import re
import secrets
import stat
import struct
import sys
import unicodedata
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, NoReturn

MAX_TEXT_BYTES = 16 * 1024 * 1024
MAX_PNG_BYTES = 150_000
MAX_PNG_PIXELS = 25_000_000

FORBIDDEN_TEXT_CHARS = (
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

FORBIDDEN_TEXT_CHARS_ALLOW_CRLF = (
    "\x00",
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

STRICT_INT_RE = re.compile(r"^(?:0|-?[1-9][0-9]*)$", re.ASCII)
HEX64_RE = re.compile(r"^[0-9a-f]{64}$", re.ASCII)
HEX40_RE = re.compile(r"^[0-9a-f]{40}$", re.ASCII)
HEX2_RE = re.compile(r"^[0-9a-f]{2}$", re.ASCII)
HEX38_RE = re.compile(r"^[0-9a-f]{38}$", re.ASCII)
PACK_FILE_RE = re.compile(
    r"^(?:pack-[0-9a-f]{40}\.(?:pack|idx|rev|bitmap|mtimes)|multi-pack-index)$",
    re.ASCII,
)
ORCID_RE = re.compile(r"^[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X]$", re.ASCII)
SEMVER_TAG_RE = re.compile(r"^v[0-9]+\.[0-9]+\.[0-9]+$", re.ASCII)
PNG_CHUNK_TYPE_RE = re.compile(rb"^[A-Za-z]{4}$")
SHA256SUMS_LINE_RE = re.compile(r"^([0-9a-f]{64})  ([^\r\n]+)$", re.ASCII)

EXPECTED_VERSION = "v1.0.1"
EXPECTED_CREATOR_NAME = "Lyle, Wayde"
EXPECTED_CREATOR_ORCID = "0009-0002-3379-4540"

ZENODO_TOP_KEYS = frozenset(
    {
        "title",
        "upload_type",
        "description",
        "creators",
        "license",
        "version",
        "keywords",
    }
)
ZENODO_CREATOR_KEYS = frozenset({"name", "affiliation", "orcid"})

RECORDS_COLUMNS = (
    "n",
    "parity",
    "halving_lines",
    "published_bound",
    "best_public_set",
    "hostile_bar_with_deletions",
    "margin_over_hostile_bar",
    "ins2_derived_bar",
    "margin_over_ins2_bar",
    "best_pseudoline_lower_bound",
    "pseudoline_class",
    "known_upper_bound",
    "symmetry",
    "witness_file",
    "sha256",
)

ALLOWED_PSEUDOLINE_CLASSES = frozenset(
    {
        "strict_leapfrog_bh",
        "first_cross_bh_tiebreak",
        "new_live_ps_prior_straight_gt_bh",
        "ties_bh",
        "below_bh",
    }
)

ALLOWED_SYMMETRY_LABELS = frozenset({"order 3", "none imposed"})

POSITIVE_CONTROLS: tuple[tuple[str, int, int], ...] = (
    ("witnesses/controls/positive_n18_h33.txt", 18, 33),
    ("witnesses/controls/positive_n24_h51.txt", 24, 51),
    ("witnesses/controls/positive_n27_h96.txt", 27, 96),
    ("witnesses/controls/positive_n28_h63.txt", 28, 63),
)

CANONICAL_FIGURE_SHA256: dict[str, str] = {
    "fig1_halving_records.png": (
        "b3f5f1d2d4a25f796ec5e8ab9535600423d773bcacb917b3885bbe5b284dbe0a"
    ),
    "fig2_standout_witnesses.png": (
        "224358f4a4b3b0cd82aeaec4581e665db1a68c1ece14ee08694029a25fc75d68"
    ),
}

IMMUTABLE_RELEASE_SHA256: dict[str, str] = {
    ".gitignore": "a54434869164be3b3c89ab11e73bd6bce02e7f4c0089e29cf4799855052d5f2e",
    "LICENSE": "87139eeaa93ec7b45b301588027b7eac36bbdf2a43389ce15e93724649624c5b",
    "README.md": "9857b383588e39c2016c656f26af436f1ff95b64596bb5cca265efa5fd55f76a",
    "data/dead_end_ledger.csv": "ebfea7912d1db0f9b53bc13082cd8fa03b4e9eb4d48da7b7cf471e4f2b467ca9",
    "data/records.csv": "85c63717d0e453115fb1bc928e034e3aea4189ad8aabc3d1a6b1385de3efaa16",
    "data/sources.md": "ddada3cbfa44ed312706f91e06472066489063c6503cc2818ca86d962e7f251b",
    "figures/fig1_halving_records.png": "b3f5f1d2d4a25f796ec5e8ab9535600423d773bcacb917b3885bbe5b284dbe0a",
    "figures/fig2_standout_witnesses.png": "224358f4a4b3b0cd82aeaec4581e665db1a68c1ece14ee08694029a25fc75d68",
    "paper/MANUSCRIPT.md": "50afdf4f644172591fa6ff62257b44e6ed313c69d8c92be700bf9c445dace5a8",
    "verification/halving_anneal.cpp": "e4e48ca27355e0a74432963e9196be88e02f859fbc68ed6beb75d5f35eb63d95",
    "witnesses/controls/positive_n18_h33.txt": "bc61daaf836cbbab86f359f9c4cc466ca8b47acd6581b8fc2b63a7d5ef2d662b",
    "witnesses/controls/positive_n24_h51.txt": "fc02ee52b14afd76a82f8a8a7ae3e97919cd462f94182872c62be4fb4e7d72c9",
    "witnesses/controls/positive_n27_h96.txt": "652b04de9a589410646847a14863aafa580f0d488cc8dfaa4fa6d2b10cc54f77",
    "witnesses/controls/positive_n28_h63.txt": "c8d4275c6f98a7f30cabd4246cb723f8bfef678f4bae8b6244d2debe7deaa052",
    "witnesses/n100_h351.txt": "60edf50f7e0309e4255f92e45b011e47a549245891a244a1c0281f6fa3fbc459",
    "witnesses/n34_h84.txt": "84a736bc2d2265f08a07cedc728dbd29fb552d7c137e7b9a63388ab1e64ecb1f",
    "witnesses/n35_h138.txt": "d2317e7404fd7363fd2f19d6fbe071cfd7b4873f9525b7422b5b98a758be47e0",
    "witnesses/n39_h162.txt": "eae7c5cf8b940489ad263f68632dab395ffaf391220a4a81e7ebd3483456f01e",
    "witnesses/n41_h175.txt": "82a38edecdc054d6b553385c8a847b427efc9f52c412e6fe820c4ec193179302",
    "witnesses/n45_h201.txt": "c06a91418e5e3ca3d2c8886f9e66f1da63d2e886c30dc88a25a31a1716a58a38",
    "witnesses/n48_h135.txt": "fff067fdc1ac9d770e2e86de2ad05d5ac9ee5704981a5973501f17259fa58e8c",
    "witnesses/n54_h159.txt": "cd914b5807560ae08387f55dc6ebb51f2776e0a3256e000b0bd04e3557fccfdc",
    "witnesses/n58_h171.txt": "f86372c1fc673531bcd424f51c7b56280625ffe04037c38608fb0c5ad0917c8d",
    "witnesses/n64_h195.txt": "4d05a4ed49c4948abc808cdaaff3fe9cf722cc8e385392e746e3bb70ecc07d68",
    "witnesses/n66_h207.txt": "3e9f149ca9de954f8b5758147adaf6f433f103001a051abce9cfc2243e49f2b7",
    "witnesses/n69_h363.txt": "d1b929ec12eaf895e739e3f1e8aabf72091ff5dc421708ab3d3ebd86a9277502",
    "witnesses/n70_h219.txt": "4472d61ec878df2058b237f2eb44f3fc50a859626e6aff08038315ae54753d73",
    "witnesses/n72_h231.txt": "2be5764142e0b9adef2223aa357a0b237f206b781b8027ef251021cc9006c1f8",
    "witnesses/n74_h236.txt": "bce632399debed71cf8549e01b48b8631df62fdeb24b16630b7463f2ff7975bb",
    "witnesses/n76_h246.txt": "9698d3d70c6cd66d0fbaa437b90334727f856cee39c60d3afe3e49d6640cece6",
    "witnesses/n78_h258.txt": "35f1e2f89b123ca1e263fba37a0fffda12f553d1440902d71e29361240732d35",
    "witnesses/n80_h264.txt": "ff02da1d74d16cec8d1332d20e6f6a508c08969d3693a85d872eea8172e63bc0",
    "witnesses/n81_h450.txt": "f272f63fa782a2f2ae3417bd6ec46bb33e2d50a1f49b079b734440769df2c8d7",
    "witnesses/n83_h461.txt": "5f35133a13b6924fe67a3403f8cdc04557e47de452b26d24ca4316b2f7431849",
    "witnesses/n84_h279.txt": "5e31911fb15025cacecca508e1c78fb8dcdc39bf5df3caa3cc8f2634b9da7fd5",
    "witnesses/n87_h492.txt": "11552b0023d51dc29d1ce79cb5b39bb9108a14a794306b6c00d18d41e9e4b04d",
    "witnesses/n90_h306.txt": "565e23c07f13f9834d9460a92b2cd52956b036e31ccfe665a28da0e53c702765",
    "witnesses/n93_h537.txt": "6c8ce771e91f39f145c7204ad4ae9acfa4093cd41a1764da069a8fb51abcd05a",
    "witnesses/n94_h321.txt": "c759a720d12bca1ad218878cd09a6088125ceeb9e529fae977a20be794a79efe",
    "witnesses/n96_h339.txt": "40c8dc36c0cd237cc037d6e36fc99aa848959182557bfa03a10e8f5b245ddd80",
    "witnesses/n98_h344.txt": "485c85d7ed003f237838b55ba311f7cce24fc32e0b0b3fe9e68b8e8e91dc7db4",
    "witnesses/n99_h582.txt": "b38c850b9a1cb3f53cc534abb4ff4764627f00757c64e658da89822050a341da",
}

MUTABLE_RELEASE_FILES = frozenset(
    {
        ".zenodo.json",
        "figures/generate_figures.py",
        "verification/release_integrity.py",
        "verification/run_verification.py",
        "verification/verify_halving.py",
        "verification/verify_halving_dual.py",
    }
)

EXPECTED_SHA256SUMS_FILES = frozenset(IMMUTABLE_RELEASE_SHA256) | MUTABLE_RELEASE_FILES
EXPECTED_REPO_FILES = EXPECTED_SHA256SUMS_FILES | {"SHA256SUMS"}
EXPECTED_REPO_DIRS = frozenset(
    {
        "data",
        "figures",
        "paper",
        "verification",
        "witnesses",
        "witnesses/controls",
    }
)

ALLOWED_GIT_TOP_DIRS = frozenset({"branches", "hooks", "info", "logs", "objects", "refs"})
ALLOWED_GIT_TOP_FILES = frozenset(
    {
        "COMMIT_EDITMSG",
        "FETCH_HEAD",
        "HEAD",
        "ORIG_HEAD",
        "config",
        "description",
        "index",
        "packed-refs",
        "shallow",
    }
)
ALLOWED_GIT_REF_ROOTS = frozenset({"heads", "tags", "remotes", "notes", "replace", "stash"})
GIT_REF_FORBIDDEN_CHARS = frozenset({" ", "~", "^", ":", "?", "*", "[", "\\"})

PNG_ALLOWED_BIT_DEPTHS: dict[int, frozenset[int]] = {
    0: frozenset({1, 2, 4, 8, 16}),
    2: frozenset({8, 16}),
    3: frozenset({1, 2, 4, 8}),
    4: frozenset({8, 16}),
    6: frozenset({8, 16}),
}
PNG_CHANNELS: dict[int, int] = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
PNG_CRITICAL_KNOWN = frozenset({b"IHDR", b"PLTE", b"IDAT", b"IEND"})
ADAM7_PASSES = (
    (0, 0, 8, 8),
    (4, 0, 8, 8),
    (0, 4, 4, 8),
    (2, 0, 4, 4),
    (0, 2, 2, 4),
    (1, 0, 2, 2),
    (0, 1, 1, 2),
)


def require(condition: object, message: str) -> None:
    """Always-on check active regardless of Python optimization flags."""
    if not condition:
        raise ValueError(message)


def require_int(value: object, label: str) -> int:
    """Verify value is an exact int (rejecting bool and other subclasses)."""
    require(type(value) is int, f"{label}: expected exact int, got {type(value).__name__}")
    return value


def require_number(value: object, label: str) -> int | float:
    """Verify value is an exact int or finite float (rejecting bool)."""
    if type(value) is int:
        return value
    if type(value) is float:
        require(math.isfinite(value), f"{label}: non-finite float rejected")
        return value
    raise ValueError(f"{label}: expected exact int or float, got {type(value).__name__}")


def nfc_lower(text: str) -> str:
    """Unicode NFC + lowercase canonicalization for filesystem alias checks."""
    return unicodedata.normalize("NFC", text).lower()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def python_subprocess_prefix() -> list[str]:
    """Build Python subprocess command propagating -B and -O/-OO flags."""
    cmd = [sys.executable, "-B"]
    if sys.flags.optimize >= 2:
        cmd.append("-OO")
    elif sys.flags.optimize == 1:
        cmd.append("-O")
    return cmd


def _lstat_or_raise(path_str: str, original_raw: str) -> os.stat_result:
    try:
        return os.lstat(path_str)
    except OSError as exc:
        raise ValueError(
            f"cannot lstat component {path_str!r} while resolving {original_raw!r}: {exc}"
        ) from exc


def _path_from_stack(stack: list[str]) -> str:
    return "/" + "/".join(stack) if stack else "/"


def resolve_safe_path_with_tail(
    raw_path: str | os.PathLike[str],
    *,
    allow_nonexistent_tail: bool = False,
    base_dir: str | os.PathLike[str] | None = None,
) -> tuple[Path, Path, list[str]]:
    """Walk raw POSIX path components before any lexical collapsing.

    Rejects symlinks at every component (allowing only macOS leading /tmp, /var,
    /etc OS symlinks) and enforces non-symlink directory checks before every '.'
    or '..' step or child descent.
    """
    raw = os.fspath(raw_path)
    require(type(raw) is str and len(raw) > 0, "path must be a non-empty string")
    require("\x00" not in raw, "path must not contain NUL bytes")
    require(not raw.startswith("//"), f"leading double-slash path rejected: {raw!r}")

    trailing_slash = raw.endswith("/") and raw != "/"
    if raw.startswith("/"):
        root_st = _lstat_or_raise("/", raw)
        require(
            not stat.S_ISLNK(root_st.st_mode) and stat.S_ISDIR(root_st.st_mode),
            "filesystem root '/' is not a non-symlink directory",
        )
        stack: list[str] = []
        raw_parts = [part for part in raw.split("/") if part != ""]
        at_root_start = True
    else:
        raw_base = os.getcwd() if base_dir is None else os.fspath(base_dir)
        base_resolved, _, base_tail = resolve_safe_path_with_tail(
            raw_base, allow_nonexistent_tail=False
        )
        require(not base_tail, f"base directory does not exist: {raw_base!r}")
        base_st = _lstat_or_raise(str(base_resolved), raw)
        require(
            not stat.S_ISLNK(base_st.st_mode) and stat.S_ISDIR(base_st.st_mode),
            f"base path is not a non-symlink directory: {base_resolved!r}",
        )
        stack = [part for part in str(base_resolved).split("/") if part != ""]
        raw_parts = [part for part in raw.split("/") if part != ""]
        at_root_start = False

    in_nonexistent_tail = False
    existing_ancestor_stack: list[str] | None = None
    tail_parts: list[str] = []

    for idx, part in enumerate(raw_parts):
        if in_nonexistent_tail:
            require(
                part not in (".", ".."),
                f"path traversal {part!r} after non-existent component in {raw!r}",
            )
            tail_parts.append(part)
            stack.append(part)
            continue

        cur_str = _path_from_stack(stack)
        cur_st = _lstat_or_raise(cur_str, raw)
        require(
            not stat.S_ISLNK(cur_st.st_mode) and stat.S_ISDIR(cur_st.st_mode),
            f"cannot traverse through non-directory {cur_str!r} in {raw!r}",
        )

        if part == ".":
            continue
        if part == "..":
            if stack:
                stack.pop()
            continue

        if (
            at_root_start
            and idx == 0
            and len(stack) == 0
            and sys.platform == "darwin"
            and part in ("tmp", "var", "etc")
        ):
            top_cand = "/" + part
            top_st = _lstat_or_raise(top_cand, raw)
            if stat.S_ISLNK(top_st.st_mode):
                link_target = os.readlink(top_cand)
                require(
                    link_target in (f"private/{part}", f"/private/{part}"),
                    f"unexpected macOS top-level symlink {top_cand!r} -> {link_target!r}",
                )
                priv_st = _lstat_or_raise("/private", raw)
                require(
                    not stat.S_ISLNK(priv_st.st_mode) and stat.S_ISDIR(priv_st.st_mode),
                    "/private is not a non-symlink directory",
                )
                priv_sub = f"/private/{part}"
                priv_sub_st = _lstat_or_raise(priv_sub, raw)
                require(
                    not stat.S_ISLNK(priv_sub_st.st_mode) and stat.S_ISDIR(priv_sub_st.st_mode),
                    f"{priv_sub} is not a non-symlink directory",
                )
                stack = ["private", part]
                continue

        cand = _path_from_stack(stack + [part])
        try:
            st = os.lstat(cand)
        except FileNotFoundError:
            require(
                allow_nonexistent_tail,
                f"path does not exist: {cand!r} (from {raw!r})",
            )
            in_nonexistent_tail = True
            existing_ancestor_stack = list(stack)
            tail_parts.append(part)
            stack.append(part)
            continue
        except OSError as exc:
            raise ValueError(
                f"cannot lstat component {cand!r} while resolving {raw!r}: {exc}"
            ) from exc

        require(not stat.S_ISLNK(st.st_mode), f"symlink component rejected: {cand!r}")
        stack.append(part)

    resolved_str = _path_from_stack(stack)
    if trailing_slash and not in_nonexistent_tail:
        final_st = _lstat_or_raise(resolved_str, raw)
        require(
            not stat.S_ISLNK(final_st.st_mode) and stat.S_ISDIR(final_st.st_mode),
            f"trailing slash on non-directory rejected: {raw!r}",
        )

    resolved = Path(resolved_str)
    ancestor = (
        Path(_path_from_stack(existing_ancestor_stack))
        if existing_ancestor_stack is not None
        else resolved
    )
    return resolved, ancestor, tail_parts


def resolve_safe_path(
    raw_path: str | os.PathLike[str],
    *,
    allow_nonexistent_tail: bool = False,
    base_dir: str | os.PathLike[str] | None = None,
) -> Path:
    resolved, _, _ = resolve_safe_path_with_tail(
        raw_path,
        allow_nonexistent_tail=allow_nonexistent_tail,
        base_dir=base_dir,
    )
    return resolved


def read_regular_bytes(
    path: str | os.PathLike[str],
    *,
    max_bytes: int = MAX_TEXT_BYTES,
    already_resolved: bool = False,
) -> bytes:
    """Read a regular non-symlink file via O_RDONLY | O_NOFOLLOW + S_ISREG."""
    require_int(max_bytes, "max_bytes")
    require(max_bytes > 0, "max_bytes must be positive")
    safe_path = Path(os.fspath(path)) if already_resolved else resolve_safe_path(path)
    try:
        lst = os.lstat(str(safe_path))
    except OSError as exc:
        raise ValueError(f"failed to stat regular file {safe_path}: {exc}") from exc
    require(
        not stat.S_ISLNK(lst.st_mode) and stat.S_ISREG(lst.st_mode),
        f"expected regular file, got mode {oct(lst.st_mode)}: {safe_path}",
    )
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(str(safe_path), flags)
    except OSError as exc:
        raise ValueError(f"failed to open regular file {safe_path}: {exc}") from exc
    try:
        st = os.fstat(fd)
        require(
            stat.S_ISREG(st.st_mode),
            f"expected regular file, got mode {oct(st.st_mode)}: {safe_path}",
        )
        require(
            st.st_size <= max_bytes,
            f"file exceeds max size ({st.st_size} > {max_bytes}): {safe_path}",
        )
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            total += len(chunk)
            require(total <= max_bytes, f"file grew past max size {max_bytes}: {safe_path}")
            chunks.append(chunk)
        return b"".join(chunks)
    finally:
        os.close(fd)


def get_repo_bytes(
    repo_root: Path,
    rel_path: str,
    bytes_cache: dict[str, bytes],
    *,
    max_bytes: int = MAX_TEXT_BYTES,
) -> bytes:
    """Single-read TOCTOU-safe repository file byte cache."""
    require(type(rel_path) is str and len(rel_path) > 0, "rel_path must be non-empty str")
    require(not rel_path.startswith("/") and "\\" not in rel_path, f"invalid rel_path: {rel_path!r}")
    parts = rel_path.split("/")
    require(all(p not in ("", ".", "..") for p in parts), f"unsafe rel_path: {rel_path!r}")
    if rel_path in bytes_cache:
        return bytes_cache[rel_path]
    full_path = resolve_safe_path(str(repo_root / rel_path))
    data = read_regular_bytes(full_path, max_bytes=max_bytes, already_resolved=True)
    bytes_cache[rel_path] = data
    return data


def _check_string_hygiene(text: str, label: str, *, allow_crlf: bool = False) -> None:
    forbidden = FORBIDDEN_TEXT_CHARS_ALLOW_CRLF if allow_crlf else FORBIDDEN_TEXT_CHARS
    for ch in forbidden:
        require(ch not in text, f"{label}: forbidden character U+{ord(ch):04X} present")
    if allow_crlf and "\r" in text:
        idx = 0
        while True:
            pos = text.find("\r", idx)
            if pos == -1:
                break
            require(
                pos + 1 < len(text) and text[pos + 1] == "\n",
                f"{label}: bare CR without LF rejected",
            )
            idx = pos + 2
    for ch in text:
        code = ord(ch)
        require(not (0xD800 <= code <= 0xDFFF), f"{label}: unpaired surrogate U+{code:04X}")


def decode_strict_utf8_lf(
    raw: bytes,
    label: str,
    *,
    require_trailing_lf: bool = True,
    allow_crlf: bool = False,
) -> str:
    """Decode raw bytes as strict UTF-8 rejecting BOM, NUL, CR, and Unicode line breaks."""
    require(type(raw) is bytes, f"{label}: expected bytes")
    require(not raw.startswith(b"\xef\xbb\xbf"), f"{label}: UTF-8 BOM rejected")
    require(b"\x00" not in raw, f"{label}: NUL byte rejected")
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{label}: invalid UTF-8: {exc}") from exc
    _check_string_hygiene(text, label, allow_crlf=allow_crlf)
    if require_trailing_lf:
        require(len(text) > 0 and text.endswith("\n"), f"{label}: missing trailing LF")
    return text


def _validate_json_tree(obj: Any, label: str) -> None:
    if obj is None or type(obj) is bool or type(obj) is int:
        return
    if type(obj) is float:
        require(math.isfinite(obj), f"{label}: non-finite float in JSON tree")
        require(
            not (obj == 0.0 and math.copysign(1.0, obj) < 0.0),
            f"{label}: negative zero float in JSON tree",
        )
        return
    if type(obj) is str:
        _check_string_hygiene(obj, label, allow_crlf=False)
        return
    if type(obj) is list:
        for item in obj:
            _validate_json_tree(item, label)
        return
    if type(obj) is dict:
        for k, v in obj.items():
            require(type(k) is str, f"{label}: non-string JSON key")
            _check_string_hygiene(k, label, allow_crlf=False)
            _validate_json_tree(v, label)
        return
    raise ValueError(f"{label}: unsupported JSON value type {type(obj).__name__}")


def loads_strict_json(raw_or_text: bytes | str, label: str) -> Any:
    """Single strict JSON parser rejecting duplicates, NaN/Inf, -0, float overflow/underflow."""
    if type(raw_or_text) is bytes:
        text = decode_strict_utf8_lf(raw_or_text, label, require_trailing_lf=True)
    elif type(raw_or_text) is str:
        _check_string_hygiene(raw_or_text, label, allow_crlf=False)
        text = raw_or_text
    else:
        raise ValueError(f"{label}: expected bytes or str for JSON input")

    def reject_constant(token: str) -> NoReturn:
        raise ValueError(f"{label}: forbidden JSON constant {token!r}")

    def parse_strict_json_int(token: str) -> int:
        require(token != "-0", f"{label}: forbidden negative zero integer token")
        return int(token)

    def parse_strict_json_float(token: str) -> float:
        value = float(token)
        require(math.isfinite(value), f"{label}: float overflow {token!r}")
        if value == 0.0:
            require(
                not (math.copysign(1.0, value) < 0.0 or token.startswith("-")),
                f"{label}: forbidden negative zero float {token!r}",
            )
            mantissa = token.split("e")[0].split("E")[0].lstrip("+-")
            require(
                not any(ch in "123456789" for ch in mantissa),
                f"{label}: float underflow to zero {token!r}",
            )
        return value

    def strict_object_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for key, val in pairs:
            require(key not in out, f"{label}: duplicate JSON key {key!r}")
            out[key] = val
        return out

    try:
        parsed = json.loads(
            text,
            parse_constant=reject_constant,
            parse_int=parse_strict_json_int,
            parse_float=parse_strict_json_float,
            object_pairs_hook=strict_object_pairs,
        )
    except json.JSONDecodeError as exc:
        raise ValueError(f"{label}: invalid JSON syntax: {exc}") from exc

    _validate_json_tree(parsed, label)
    return parsed


def dumps_strict_json(obj: Any, label: str = "json") -> str:
    """Serialize JSON strictly with allow_nan=False and trailing LF."""
    _validate_json_tree(obj, label)
    return json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def validate_orcid(orcid: object) -> str:
    """Validate ASCII ORCID syntax and ISO 7064 MOD 11-2 checksum."""
    require(type(orcid) is str, "ORCID must be a string")
    require(orcid.isascii(), f"ORCID must be ASCII: {orcid!r}")
    require(bool(ORCID_RE.fullmatch(orcid)), f"invalid ORCID format: {orcid!r}")
    digits = orcid.replace("-", "")
    total = 0
    for ch in digits[:15]:
        total = (total + int(ch)) * 2
    remainder = total % 11
    result = (12 - remainder) % 11
    expected_check = "X" if result == 10 else str(result)
    require(
        digits[15] == expected_check,
        f"ORCID ISO 7064 MOD 11-2 checksum mismatch: {orcid!r} (expected {expected_check})",
    )
    return orcid


def validate_zenodo_json(raw_bytes: bytes) -> dict[str, Any]:
    """Validate closed-schema .zenodo.json metadata and creator ORCID."""
    doc = loads_strict_json(raw_bytes, ".zenodo.json")
    require(type(doc) is dict, ".zenodo.json: root must be a JSON object")
    require(
        set(doc.keys()) == ZENODO_TOP_KEYS,
        f".zenodo.json: unexpected top-level keys {sorted(doc.keys())}",
    )

    for field in ("title", "description", "license", "upload_type", "version"):
        val = doc[field]
        require(
            type(val) is str and len(val) > 0 and val == val.strip(),
            f".zenodo.json: field {field!r} must be a non-empty trimmed string",
        )

    require(doc["upload_type"] == "dataset", ".zenodo.json: upload_type must be 'dataset'")
    require(doc["license"] == "MIT", ".zenodo.json: license must be 'MIT'")
    require(
        bool(SEMVER_TAG_RE.fullmatch(doc["version"])),
        f".zenodo.json: invalid version tag {doc['version']!r}",
    )
    require(
        doc["version"] == EXPECTED_VERSION,
        f".zenodo.json: expected version {EXPECTED_VERSION!r}, got {doc['version']!r}",
    )

    keywords = doc["keywords"]
    require(type(keywords) is list and len(keywords) > 0, ".zenodo.json: keywords must be non-empty list")
    seen_kw: set[str] = set()
    for kw in keywords:
        require(
            type(kw) is str and len(kw) > 0 and kw == kw.strip(),
            f".zenodo.json: invalid keyword {kw!r}",
        )
        require(kw not in seen_kw, f".zenodo.json: duplicate keyword {kw!r}")
        seen_kw.add(kw)

    creators = doc["creators"]
    require(type(creators) is list and len(creators) == 1, ".zenodo.json: expected exactly 1 creator")
    found_primary = False
    for entry in creators:
        require(type(entry) is dict, ".zenodo.json: creator entry must be an object")
        require(
            set(entry.keys()) == ZENODO_CREATOR_KEYS,
            f".zenodo.json: unexpected creator keys {sorted(entry.keys())}",
        )
        for field in ("name", "affiliation", "orcid"):
            val = entry[field]
            require(
                type(val) is str and len(val) > 0 and val == val.strip(),
                f".zenodo.json: creator {field!r} must be a non-empty trimmed string",
            )
        validate_orcid(entry["orcid"])
        if entry["name"] == EXPECTED_CREATOR_NAME and entry["orcid"] == EXPECTED_CREATOR_ORCID:
            found_primary = True
    require(
        found_primary,
        f".zenodo.json: missing creator {EXPECTED_CREATOR_NAME!r} with ORCID {EXPECTED_CREATOR_ORCID!r}",
    )
    return doc


def parse_strict_int(token: object, label: str) -> int:
    """Parse a strict base-10 integer string (no '+', no '-0', no leading zeros)."""
    require(type(token) is str, f"{label}: integer token must be str")
    require(bool(STRICT_INT_RE.fullmatch(token)), f"{label}: invalid integer literal {token!r}")
    return int(token)


def parse_records_csv(raw_bytes: bytes) -> list[dict[str, Any]]:
    """Parse and strictly validate data/records.csv from raw LF-only UTF-8 bytes."""
    text = decode_strict_utf8_lf(raw_bytes, "data/records.csv", require_trailing_lf=True)
    lines = text[:-1].split("\n")
    require(len(lines) >= 2, "data/records.csv: missing header or rows")
    reader = csv.reader(io.StringIO(text, newline=""))
    all_rows = list(reader)
    require(len(all_rows) == 29, f"data/records.csv: expected 1 header + 28 rows, got {len(all_rows)}")
    header = tuple(all_rows[0])
    require(header == RECORDS_COLUMNS, f"data/records.csv: unexpected columns {header!r}")

    records: list[dict[str, Any]] = []
    seen_n: set[int] = set()
    prev_n = 0
    for idx, raw_row in enumerate(all_rows[1:], start=2):
        require(
            len(raw_row) == len(RECORDS_COLUMNS),
            f"data/records.csv line {idx}: expected {len(RECORDS_COLUMNS)} fields, got {len(raw_row)}",
        )
        row = dict(zip(RECORDS_COLUMNS, raw_row))
        n = parse_strict_int(row["n"], f"records.csv line {idx} n")
        parity = row["parity"]
        h = parse_strict_int(row["halving_lines"], f"records.csv line {idx} halving_lines")
        pub = parse_strict_int(row["published_bound"], f"records.csv line {idx} published_bound")
        best_pub = parse_strict_int(row["best_public_set"], f"records.csv line {idx} best_public_set")
        bar = parse_strict_int(
            row["hostile_bar_with_deletions"],
            f"records.csv line {idx} hostile_bar_with_deletions",
        )
        margin = parse_strict_int(
            row["margin_over_hostile_bar"],
            f"records.csv line {idx} margin_over_hostile_bar",
        )
        ins2 = parse_strict_int(row["ins2_derived_bar"], f"records.csv line {idx} ins2_derived_bar")
        m_ins2 = parse_strict_int(
            row["margin_over_ins2_bar"],
            f"records.csv line {idx} margin_over_ins2_bar",
        )
        ps = parse_strict_int(
            row["best_pseudoline_lower_bound"],
            f"records.csv line {idx} best_pseudoline_lower_bound",
        )
        ps_class = row["pseudoline_class"]
        ub = parse_strict_int(row["known_upper_bound"], f"records.csv line {idx} known_upper_bound")
        sym = row["symmetry"]
        witness_file = row["witness_file"]
        expected_sha = row["sha256"]

        require(n > prev_n and n not in seen_n, f"records.csv line {idx}: n={n} not strictly increasing")
        seen_n.add(n)
        prev_n = n
        expected_parity = "even" if n % 2 == 0 else "odd"
        require(parity == expected_parity, f"records.csv line {idx}: parity mismatch for n={n}")
        require(h - bar == margin and margin > 0, f"records.csv line {idx}: margin mismatch")
        require(h - ins2 == m_ins2 and m_ins2 > 0, f"records.csv line {idx}: ins2 margin mismatch")
        require(pub <= best_pub <= bar <= ins2 < h < ub, f"records.csv line {idx}: bound ordering violation")
        require(ps_class in ALLOWED_PSEUDOLINE_CLASSES, f"records.csv line {idx}: unknown pseudoline_class {ps_class!r}")
        require(sym in ALLOWED_SYMMETRY_LABELS, f"records.csv line {idx}: unknown symmetry {sym!r}")
        require(
            witness_file == f"witnesses/n{n}_h{h}.txt",
            f"records.csv line {idx}: unexpected witness_file {witness_file!r}",
        )
        require(bool(HEX64_RE.fullmatch(expected_sha)), f"records.csv line {idx}: invalid sha256 {expected_sha!r}")

        records.append(
            {
                "n": n,
                "parity": parity,
                "h": h,
                "pub": pub,
                "best_pub": best_pub,
                "bar": bar,
                "margin": margin,
                "ins2": ins2,
                "m_ins2": m_ins2,
                "ps": ps,
                "ps_class": ps_class,
                "ub": ub,
                "sym": sym,
                "witness_file": witness_file,
                "sha256": expected_sha,
            }
        )

    return records


def parse_witness_points(raw_bytes: bytes, label: str) -> list[tuple[int, int]]:
    """Parse integer point coordinates from strict UTF-8 LF-only witness bytes."""
    text = decode_strict_utf8_lf(raw_bytes, label, require_trailing_lf=True)
    pts: list[tuple[int, int]] = []
    for line_no, line in enumerate(text[:-1].split("\n"), start=1):
        body = line.split("#", 1)[0]
        tokens = body.split()
        if not tokens:
            continue
        require(
            len(tokens) == 2,
            f"{label} line {line_no}: expected exactly 2 integer coordinates, got {len(tokens)}",
        )
        x = parse_strict_int(tokens[0], f"{label} line {line_no} x")
        y = parse_strict_int(tokens[1], f"{label} line {line_no} y")
        pts.append((x, y))
    require(len(pts) >= 4, f"{label}: fewer than 4 points ({len(pts)})")
    return pts


def check_order3_symmetry(pts: list[tuple[int, int]]) -> bool:
    point_set = set(pts)
    return all((-y, x - y) in point_set for x, y in pts)


def validate_git_ref_name(ref_name: str, label: str) -> None:
    """Validate git ref path under refs/ rejecting traversal, .lock, and special chars."""
    require(type(ref_name) is str and len(ref_name) > 0, f"{label}: empty ref name")
    require(ref_name.isascii(), f"{label}: non-ASCII ref name {ref_name!r}")
    require(ref_name.startswith("refs/"), f"{label}: ref must start with 'refs/': {ref_name!r}")
    require(not ref_name.endswith("/"), f"{label}: trailing slash in ref: {ref_name!r}")
    require(".." not in ref_name, f"{label}: '..' forbidden in ref: {ref_name!r}")
    require("@{" not in ref_name, f"{label}: '@{{' forbidden in ref: {ref_name!r}")
    parts = ref_name.split("/")
    require(len(parts) >= 3, f"{label}: ref must have namespace and name: {ref_name!r}")
    require(
        parts[1] in ALLOWED_GIT_REF_ROOTS,
        f"{label}: disallowed ref namespace {parts[1]!r} in {ref_name!r}",
    )
    for seg in parts[1:]:
        require(len(seg) > 0, f"{label}: empty ref segment in {ref_name!r}")
        require(not seg.startswith("."), f"{label}: leading dot in ref segment {seg!r}")
        require(not seg.endswith("."), f"{label}: trailing dot in ref segment {seg!r}")
        require(not seg.endswith(".lock"), f"{label}: .lock ref segment rejected: {seg!r}")
        for ch in seg:
            code = ord(ch)
            require(
                code >= 0x20 and code != 0x7F and ch not in GIT_REF_FORBIDDEN_CHARS,
                f"{label}: forbidden character {ch!r} in ref {ref_name!r}",
            )


def _raise_walk_error(exc: OSError) -> NoReturn:
    raise ValueError(f"directory walk error: {exc}") from exc


def validate_git_dir(git_dir: Path) -> None:
    """Strictly validate a top-level .git directory when present."""
    st = _lstat_or_raise(str(git_dir), str(git_dir))
    require(
        not stat.S_ISLNK(st.st_mode) and stat.S_ISDIR(st.st_mode),
        f".git must be a non-symlink directory: {git_dir}",
    )

    try:
        top_entries = sorted(os.listdir(git_dir))
    except OSError as exc:
        raise ValueError(f"cannot list .git directory: {exc}") from exc

    top_set = set(top_entries)
    for required_entry in ("HEAD", "config", "objects", "refs"):
        require(required_entry in top_set, f".git missing required entry {required_entry!r}")

    for name in top_entries:
        entry_path = git_dir / name
        est = _lstat_or_raise(str(entry_path), str(entry_path))
        require(not stat.S_ISLNK(est.st_mode), f".git top-level symlink rejected: {name!r}")
        if stat.S_ISDIR(est.st_mode):
            require(
                name in ALLOWED_GIT_TOP_DIRS,
                f".git unexpected top-level directory rejected: {name!r}",
            )
        elif stat.S_ISREG(est.st_mode):
            require(
                name in ALLOWED_GIT_TOP_FILES,
                f".git unexpected top-level file rejected: {name!r}",
            )
        else:
            raise ValueError(f".git non-regular top-level entry rejected: {name!r}")

    # Validate .git/HEAD
    head_raw = read_regular_bytes(git_dir / "HEAD", already_resolved=True)
    head_text = decode_strict_utf8_lf(head_raw, ".git/HEAD", require_trailing_lf=True)
    head_lines = head_text[:-1].split("\n")
    require(len(head_lines) == 1, ".git/HEAD must contain exactly one line")
    head_val = head_lines[0]
    if head_val.startswith("ref: "):
        validate_git_ref_name(head_val[5:], ".git/HEAD")
    else:
        require(
            bool(HEX40_RE.fullmatch(head_val)),
            f".git/HEAD must be a 40-hex SHA or valid ref: {head_val!r}",
        )

    # Validate .git/config
    cfg_raw = read_regular_bytes(git_dir / "config", already_resolved=True)
    cfg_text = decode_strict_utf8_lf(cfg_raw, ".git/config", require_trailing_lf=True)
    has_core_section = any(line.strip() == "[core]" for line in cfg_text[:-1].split("\n"))
    require(has_core_section, ".git/config missing [core] section")

    # Validate .git/objects/
    objects_dir = git_dir / "objects"
    for obj_entry in sorted(os.listdir(objects_dir)):
        obj_path = objects_dir / obj_entry
        ost = _lstat_or_raise(str(obj_path), str(obj_path))
        require(
            not stat.S_ISLNK(ost.st_mode) and stat.S_ISDIR(ost.st_mode),
            f".git/objects entry must be a non-symlink directory: {obj_entry!r}",
        )
        if obj_entry == "info":
            for child in sorted(os.listdir(obj_path)):
                cpath = obj_path / child
                cst = _lstat_or_raise(str(cpath), str(cpath))
                require(not stat.S_ISLNK(cst.st_mode), f".git/objects/info symlink: {child!r}")
                require(
                    stat.S_ISREG(cst.st_mode),
                    f".git/objects/info non-regular entry rejected: {child!r}",
                )
        elif obj_entry == "pack":
            for child in sorted(os.listdir(obj_path)):
                cpath = obj_path / child
                cst = _lstat_or_raise(str(cpath), str(cpath))
                require(
                    not stat.S_ISLNK(cst.st_mode) and stat.S_ISREG(cst.st_mode),
                    f".git/objects/pack non-regular entry rejected: {child!r}",
                )
                require(
                    bool(PACK_FILE_RE.fullmatch(child)),
                    f".git/objects/pack unexpected filename rejected: {child!r}",
                )
        elif HEX2_RE.fullmatch(obj_entry):
            for child in sorted(os.listdir(obj_path)):
                cpath = obj_path / child
                cst = _lstat_or_raise(str(cpath), str(cpath))
                require(
                    not stat.S_ISLNK(cst.st_mode) and stat.S_ISREG(cst.st_mode),
                    f".git/objects/{obj_entry} non-regular entry rejected: {child!r}",
                )
                require(
                    bool(HEX38_RE.fullmatch(child)),
                    f".git/objects/{obj_entry} invalid loose object name: {child!r}",
                )
        else:
            raise ValueError(f".git/objects unexpected entry rejected: {obj_entry!r}")

    # Validate .git/refs/
    refs_dir = git_dir / "refs"
    for ref_root in sorted(os.listdir(refs_dir)):
        require(
            ref_root in ALLOWED_GIT_REF_ROOTS,
            f".git/refs unexpected namespace rejected: {ref_root!r}",
        )
        rpath = refs_dir / ref_root
        rst = _lstat_or_raise(str(rpath), str(rpath))
        require(not stat.S_ISLNK(rst.st_mode), f".git/refs symlink rejected: {ref_root!r}")
        if stat.S_ISREG(rst.st_mode):
            require(ref_root == "stash", f".git/refs/{ref_root} must be a directory")
            raw_ref = read_regular_bytes(rpath, already_resolved=True)
            ref_txt = decode_strict_utf8_lf(raw_ref, ".git/refs/stash", require_trailing_lf=True)
            ref_lines = ref_txt[:-1].split("\n")
            require(len(ref_lines) == 1 and bool(HEX40_RE.fullmatch(ref_lines[0])), "invalid .git/refs/stash")
        else:
            require(stat.S_ISDIR(rst.st_mode), f".git/refs/{ref_root} must be directory")
            for cur_root, cur_dirs, cur_files in os.walk(
                rpath, topdown=True, onerror=_raise_walk_error, followlinks=False
            ):
                cur_dirs.sort()
                cur_files.sort()
                for dname in cur_dirs:
                    dp = Path(cur_root) / dname
                    dst = _lstat_or_raise(str(dp), str(dp))
                    require(
                        not stat.S_ISLNK(dst.st_mode) and stat.S_ISDIR(dst.st_mode),
                        f".git/refs symlink or non-directory rejected: {dp}",
                    )
                for fname in cur_files:
                    fp = Path(cur_root) / fname
                    fst = _lstat_or_raise(str(fp), str(fp))
                    require(
                        not stat.S_ISLNK(fst.st_mode) and stat.S_ISREG(fst.st_mode),
                        f".git/refs symlink or non-regular file rejected: {fp}",
                    )
                    rel_ref = "refs/" + fp.relative_to(refs_dir).as_posix()
                    validate_git_ref_name(rel_ref, f".git/{rel_ref}")
                    raw_ref = read_regular_bytes(fp, already_resolved=True)
                    ref_txt = decode_strict_utf8_lf(raw_ref, f".git/{rel_ref}", require_trailing_lf=True)
                    ref_lines = ref_txt[:-1].split("\n")
                    require(len(ref_lines) == 1, f".git/{rel_ref}: expected single line")
                    rv = ref_lines[0]
                    if rv.startswith("ref: "):
                        validate_git_ref_name(rv[5:], f".git/{rel_ref}")
                    else:
                        require(bool(HEX40_RE.fullmatch(rv)), f".git/{rel_ref}: invalid SHA {rv!r}")

    # Full recursive walk of .git: zero symlinks, zero non-regular files, zero unreadable subtrees, zero .py files
    for cur_root, cur_dirs, cur_files in os.walk(
        git_dir, topdown=True, onerror=_raise_walk_error, followlinks=False
    ):
        cur_dirs.sort()
        cur_files.sort()
        for dname in cur_dirs:
            dp = Path(cur_root) / dname
            dst = _lstat_or_raise(str(dp), str(dp))
            require(
                not stat.S_ISLNK(dst.st_mode) and stat.S_ISDIR(dst.st_mode),
                f".git symlink or non-directory rejected: {dp}",
            )
            require(
                not dname.lower().endswith((".py", ".pyc", ".pyo")),
                f".git forbidden Python entry rejected: {dp}",
            )
        for fname in cur_files:
            fp = Path(cur_root) / fname
            fst = _lstat_or_raise(str(fp), str(fp))
            require(
                not stat.S_ISLNK(fst.st_mode) and stat.S_ISREG(fst.st_mode),
                f".git symlink or non-regular file rejected: {fp}",
            )
            require(
                not fname.lower().endswith((".py", ".pyc", ".pyo")),
                f".git forbidden Python file rejected: {fp}",
            )


def scan_repo_inventory(repo_root: Path, bytes_cache: dict[str, bytes]) -> list[str]:
    """Recursively scan repository inventory with followlinks=False and strict closure."""
    found_dirs: set[str] = set()
    found_files: set[str] = set()
    has_git = False

    for cur_root, cur_dirs, cur_files in os.walk(
        repo_root, topdown=True, onerror=_raise_walk_error, followlinks=False
    ):
        cur_dirs.sort()
        cur_files.sort()
        cur_path = Path(cur_root)
        is_top = cur_path == repo_root

        kept_dirs: list[str] = []
        for dname in cur_dirs:
            dp = cur_path / dname
            dst = _lstat_or_raise(str(dp), str(dp))
            require(
                not stat.S_ISLNK(dst.st_mode),
                f"repository symlink directory rejected: {dp.relative_to(repo_root).as_posix()}",
            )
            require(
                stat.S_ISDIR(dst.st_mode),
                f"repository non-directory entry in dirnames: {dp}",
            )
            if is_top and dname == ".git":
                has_git = True
                continue
            rel_dir = dp.relative_to(repo_root).as_posix()
            found_dirs.add(rel_dir)
            kept_dirs.append(dname)
        cur_dirs[:] = kept_dirs

        for fname in cur_files:
            fp = cur_path / fname
            fst = _lstat_or_raise(str(fp), str(fp))
            rel_file = fp.relative_to(repo_root).as_posix()
            require(
                not stat.S_ISLNK(fst.st_mode),
                f"repository symlink file rejected: {rel_file}",
            )
            require(
                stat.S_ISREG(fst.st_mode),
                f"repository non-regular file rejected: {rel_file}",
            )
            if is_top and fname == ".git":
                raise ValueError("top-level .git regular file rejected; must be a directory")
            found_files.add(rel_file)
            if rel_file not in bytes_cache:
                bytes_cache[rel_file] = read_regular_bytes(fp, already_resolved=True)

    surplus_dirs = sorted(found_dirs - EXPECTED_REPO_DIRS)
    missing_dirs = sorted(EXPECTED_REPO_DIRS - found_dirs)
    require(not surplus_dirs, f"unexpected repository directories: {surplus_dirs}")
    require(not missing_dirs, f"missing repository directories: {missing_dirs}")

    surplus_files = sorted(found_files - EXPECTED_REPO_FILES)
    missing_files = sorted(EXPECTED_REPO_FILES - found_files)
    require(not surplus_files, f"unexpected repository files: {surplus_files}")
    require(not missing_files, f"missing repository files: {missing_files}")

    if has_git:
        validate_git_dir(repo_root / ".git")

    return sorted(found_files)


def validate_sha256sums(repo_root: Path, bytes_cache: dict[str, bytes]) -> dict[str, str]:
    """Validate SHA256SUMS format, strict sort order, exact file set, and digests."""
    raw = get_repo_bytes(repo_root, "SHA256SUMS", bytes_cache)
    text = decode_strict_utf8_lf(raw, "SHA256SUMS", require_trailing_lf=True)
    lines = text[:-1].split("\n")
    require(len(lines) > 0, "SHA256SUMS must not be empty")

    entries: dict[str, str] = {}
    paths_in_order: list[str] = []
    for line_no, line in enumerate(lines, start=1):
        match = SHA256SUMS_LINE_RE.fullmatch(line)
        require(
            match is not None,
            f"SHA256SUMS line {line_no}: malformed entry {line!r}",
        )
        digest, rel_path = match.group(1), match.group(2)
        require(rel_path not in entries, f"SHA256SUMS line {line_no}: duplicate path {rel_path!r}")
        require(rel_path != "SHA256SUMS", "SHA256SUMS must not list itself")
        entries[rel_path] = digest
        paths_in_order.append(rel_path)

    require(
        paths_in_order == sorted(paths_in_order),
        "SHA256SUMS entries are not strictly sorted by path",
    )
    require(
        set(entries.keys()) == EXPECTED_SHA256SUMS_FILES,
        f"SHA256SUMS file set mismatch: extra={sorted(set(entries) - EXPECTED_SHA256SUMS_FILES)}, "
        f"missing={sorted(EXPECTED_SHA256SUMS_FILES - set(entries))}",
    )

    for rel_path, expected_digest in entries.items():
        actual_digest = sha256_bytes(get_repo_bytes(repo_root, rel_path, bytes_cache))
        require(
            actual_digest == expected_digest,
            f"SHA256SUMS digest mismatch for {rel_path}: expected {expected_digest}, got {actual_digest}",
        )
    return entries


def validate_immutable_digests(repo_root: Path, bytes_cache: dict[str, bytes]) -> None:
    """Verify pinned SHA-256 digests for all immutable release files."""
    for rel_path, pinned_digest in sorted(IMMUTABLE_RELEASE_SHA256.items()):
        actual_digest = sha256_bytes(get_repo_bytes(repo_root, rel_path, bytes_cache))
        require(
            actual_digest == pinned_digest,
            f"immutable release digest mismatch for {rel_path}: expected {pinned_digest}, got {actual_digest}",
        )


def _paeth_predictor(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _check_indexed_scanlines_bounds(
    raw_image: bytes,
    width: int,
    height: int,
    bit_depth: int,
    interlace: int,
    plte_entries: int,
    label: str,
) -> None:
    """Unfilter PNG scanlines (filters 0..4) and check palette index bounds."""
    passes = (
        [(width, height)]
        if interlace == 0
        else [
            ((width - x0 + dx - 1) // dx, (height - y0 + dy - 1) // dy)
            for x0, y0, dx, dy in ADAM7_PASSES
            if width > x0 and height > y0
        ]
    )
    offset = 0
    for pw, ph in passes:
        if pw <= 0 or ph <= 0:
            continue
        payload_len = (pw * bit_depth + 7) // 8
        prev_row = bytes(payload_len)
        for row_idx in range(ph):
            fbyte = raw_image[offset]
            require(fbyte in (0, 1, 2, 3, 4), f"{label}: invalid PNG filter byte {fbyte} at row {row_idx}")
            row_enc = raw_image[offset + 1 : offset + 1 + payload_len]
            offset += 1 + payload_len

            if fbyte == 0:
                recon = row_enc
            else:
                out = bytearray(payload_len)
                if fbyte == 1:
                    prev_b = 0
                    for i, b in enumerate(row_enc):
                        val = (b + prev_b) & 0xFF
                        out[i] = val
                        prev_b = val
                elif fbyte == 2:
                    for i, b in enumerate(row_enc):
                        out[i] = (b + prev_row[i]) & 0xFF
                elif fbyte == 3:
                    prev_b = 0
                    for i, b in enumerate(row_enc):
                        val = (b + ((prev_b + prev_row[i]) >> 1)) & 0xFF
                        out[i] = val
                        prev_b = val
                else:
                    prev_b = 0
                    up_left = 0
                    for i, b in enumerate(row_enc):
                        up = prev_row[i]
                        val = (b + _paeth_predictor(prev_b, up, up_left)) & 0xFF
                        out[i] = val
                        prev_b = val
                        up_left = up
                recon = bytes(out)

            if bit_depth == 8:
                if recon:
                    require(
                        max(recon) < plte_entries,
                        f"{label}: palette index out of bounds ({max(recon)} >= {plte_entries})",
                    )
            else:
                mask = (1 << bit_depth) - 1
                pixels_checked = 0
                for byte_val in recon:
                    shift = 8 - bit_depth
                    while shift >= 0 and pixels_checked < pw:
                        idx_val = (byte_val >> shift) & mask
                        require(
                            idx_val < plte_entries,
                            f"{label}: palette index out of bounds ({idx_val} >= {plte_entries})",
                        )
                        pixels_checked += 1
                        shift -= bit_depth
            prev_row = recon
    require(offset == len(raw_image), f"{label}: scanline byte offset mismatch")


def validate_png_bytes(
    data: bytes,
    label: str,
    *,
    max_bytes: int = MAX_PNG_BYTES,
    expected_sha256: str | None = None,
    check_pillow: bool = False,
) -> tuple[int, int]:
    """Full structural PNG validation (+ optional Pillow verify/load and SHA-256 pin)."""
    require(type(data) is bytes, f"{label}: PNG payload must be bytes")
    require_int(max_bytes, "max_bytes")
    require(0 < len(data) <= max_bytes, f"{label}: PNG size {len(data)} outside (0, {max_bytes}]")
    require(data.startswith(b"\x89PNG\r\n\x1a\n"), f"{label}: invalid PNG signature")

    pos = 8
    seen_ihdr = False
    seen_plte = False
    seen_idat = False
    idat_finished = False
    seen_iend = False
    idat_chunks: list[bytes] = []

    width = 0
    height = 0
    bit_depth = 0
    color_type = 0
    interlace = 0
    plte_entries = 0

    while pos < len(data):
        require(pos + 12 <= len(data), f"{label}: truncated PNG chunk header at offset {pos}")
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        require(length <= 0x7FFFFFFF, f"{label}: PNG chunk length exceeds 2^31-1")
        ctype = data[pos + 4 : pos + 8]
        require(
            bool(PNG_CHUNK_TYPE_RE.fullmatch(ctype)),
            f"{label}: invalid PNG chunk type {ctype!r}",
        )
        end_data = pos + 8 + length
        require(end_data + 4 <= len(data), f"{label}: truncated PNG chunk {ctype!r}")
        cdata = data[pos + 8 : end_data]
        crc_stored = struct.unpack(">I", data[end_data : end_data + 4])[0]
        crc_calc = zlib.crc32(ctype + cdata) & 0xFFFFFFFF
        require(
            crc_calc == crc_stored,
            f"{label}: PNG CRC32 mismatch in chunk {ctype!r}",
        )
        pos = end_data + 4

        require(not seen_iend, f"{label}: trailing chunk {ctype!r} after IEND")

        if not seen_ihdr:
            require(ctype == b"IHDR", f"{label}: first chunk must be IHDR, got {ctype!r}")
            require(length == 13, f"{label}: IHDR length must be 13, got {length}")
            width, height, bit_depth, color_type, comp, filt, interlace = struct.unpack(
                ">IIBBBBB", cdata
            )
            require(width > 0 and height > 0, f"{label}: non-positive PNG dimensions {width}x{height}")
            require(
                width * height <= MAX_PNG_PIXELS,
                f"{label}: PNG dimensions exceed pixel limit: {width}x{height}",
            )
            require(color_type in PNG_ALLOWED_BIT_DEPTHS, f"{label}: invalid PNG color_type {color_type}")
            require(
                bit_depth in PNG_ALLOWED_BIT_DEPTHS[color_type],
                f"{label}: invalid bit_depth {bit_depth} for color_type {color_type}",
            )
            require(comp == 0, f"{label}: unsupported PNG compression method {comp}")
            require(filt == 0, f"{label}: unsupported PNG filter method {filt}")
            require(interlace in (0, 1), f"{label}: invalid PNG interlace method {interlace}")
            seen_ihdr = True
            continue

        require(ctype != b"IHDR", f"{label}: duplicate IHDR chunk")

        is_critical = (ctype[0] & 0x20) == 0
        if is_critical:
            require(ctype in PNG_CRITICAL_KNOWN, f"{label}: unknown critical chunk {ctype!r}")

        if ctype == b"PLTE":
            require(not seen_plte, f"{label}: duplicate PLTE chunk")
            require(not seen_idat, f"{label}: PLTE chunk must precede IDAT")
            require(
                color_type not in (0, 4),
                f"{label}: PLTE chunk forbidden for grayscale color_type {color_type}",
            )
            require(length > 0 and length % 3 == 0 and length <= 768, f"{label}: invalid PLTE length {length}")
            if color_type == 3:
                max_plte_bytes = 3 * (1 << bit_depth)
                require(
                    length <= max_plte_bytes,
                    f"{label}: PLTE length {length} exceeds {max_plte_bytes} for bit_depth {bit_depth}",
                )
            plte_entries = length // 3
            seen_plte = True
        elif ctype == b"IDAT":
            require(not idat_finished, f"{label}: non-contiguous IDAT chunk")
            seen_idat = True
            idat_chunks.append(cdata)
        else:
            if seen_idat:
                idat_finished = True
            if ctype == b"IEND":
                require(length == 0, f"{label}: IEND chunk must be empty, got {length} bytes")
                require(pos == len(data), f"{label}: trailing bytes after IEND")
                seen_iend = True

    require(seen_ihdr, f"{label}: missing IHDR chunk")
    require(seen_idat, f"{label}: missing IDAT chunk")
    require(seen_iend, f"{label}: missing IEND chunk")
    require(pos == len(data), f"{label}: unparsed trailing bytes")
    if color_type == 3:
        require(seen_plte, f"{label}: indexed PNG missing required PLTE chunk")

    bpp = PNG_CHANNELS[color_type] * bit_depth
    if interlace == 0:
        row_stride = 1 + (width * bpp + 7) // 8
        expected_raw_len = height * row_stride
    else:
        expected_raw_len = 0
        for x0, y0, dx, dy in ADAM7_PASSES:
            if width > x0 and height > y0:
                pw = (width - x0 + dx - 1) // dx
                ph = (height - y0 + dy - 1) // dy
                expected_raw_len += ph * (1 + (pw * bpp + 7) // 8)

    decomp = zlib.decompressobj()
    try:
        raw_image = decomp.decompress(b"".join(idat_chunks), expected_raw_len + 1)
        raw_image += decomp.flush()
    except zlib.error as exc:
        raise ValueError(f"{label}: IDAT zlib decompression error: {exc}") from exc

    require(decomp.eof, f"{label}: truncated zlib stream in IDAT")
    require(decomp.unused_data == b"", f"{label}: trailing unused data after zlib stream")
    require(decomp.unconsumed_tail == b"", f"{label}: unconsumed zlib data beyond expected scanlines")
    require(
        len(raw_image) == expected_raw_len,
        f"{label}: decompressed scanline length {len(raw_image)} != expected {expected_raw_len}",
    )

    if color_type == 3:
        _check_indexed_scanlines_bounds(
            raw_image, width, height, bit_depth, interlace, plte_entries, label
        )
    elif interlace == 0:
        for row_idx in range(height):
            fbyte = raw_image[row_idx * row_stride]
            require(fbyte in (0, 1, 2, 3, 4), f"{label}: invalid PNG filter byte {fbyte} at row {row_idx}")
    else:
        offset = 0
        for x0, y0, dx, dy in ADAM7_PASSES:
            if width > x0 and height > y0:
                pw = (width - x0 + dx - 1) // dx
                ph = (height - y0 + dy - 1) // dy
                stride = 1 + (pw * bpp + 7) // 8
                for row_idx in range(ph):
                    fbyte = raw_image[offset + row_idx * stride]
                    require(fbyte in (0, 1, 2, 3, 4), f"{label}: invalid PNG filter byte {fbyte}")
                offset += ph * stride

    if check_pillow:
        from PIL import Image

        try:
            with Image.open(io.BytesIO(data)) as im_verify:
                im_verify.verify()
            with Image.open(io.BytesIO(data)) as im_load:
                im_load.load()
                require(
                    im_load.size == (width, height),
                    f"{label}: Pillow size {im_load.size} != IHDR {(width, height)}",
                )
                if color_type == 3:
                    require(im_load.mode == "P", f"{label}: expected Pillow mode 'P', got {im_load.mode!r}")
                    lo, hi = im_load.getextrema()
                    require(
                        type(lo) is int and type(hi) is int and 0 <= lo and hi < plte_entries,
                        f"{label}: Pillow palette index bounds {(lo, hi)} outside [0, {plte_entries})",
                    )
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(f"{label}: Pillow validation failed: {exc}") from exc

    if expected_sha256 is not None:
        actual = sha256_bytes(data)
        require(
            actual == expected_sha256,
            f"{label}: SHA-256 mismatch: expected {expected_sha256}, got {actual}",
        )

    return width, height


def collect_protected_inodes(
    repo_root: Path,
    *,
    excluded_rel_paths: frozenset[str] = frozenset(),
) -> frozenset[tuple[int, int]]:
    """Collect (st_dev, st_ino) for every non-canonical repo file including .git/."""
    protected: set[tuple[int, int]] = set()
    for cur_root, cur_dirs, cur_files in os.walk(
        repo_root, topdown=True, onerror=_raise_walk_error, followlinks=False
    ):
        cur_dirs.sort()
        cur_files.sort()
        cur_path = Path(cur_root)
        for dname in cur_dirs:
            dp = cur_path / dname
            dst = _lstat_or_raise(str(dp), str(dp))
            require(not stat.S_ISLNK(dst.st_mode), f"symlink directory inside repository: {dp}")
            protected.add((dst.st_dev, dst.st_ino))
        for fname in cur_files:
            fp = cur_path / fname
            fst = _lstat_or_raise(str(fp), str(fp))
            require(not stat.S_ISLNK(fst.st_mode), f"symlink file inside repository: {fp}")
            rel = fp.relative_to(repo_root).as_posix()
            if rel in excluded_rel_paths:
                continue
            protected.add((fst.st_dev, fst.st_ino))
    return frozenset(protected)


@dataclass
class BoundOutputDirectory:
    ancestor_fd: int
    ancestor_dev_ino: tuple[int, int]
    ancestor_path: Path
    tail_parts: list[str]
    target_path: Path
    is_canonical_figures_dir: bool

    def close(self) -> None:
        if self.ancestor_fd >= 0:
            os.close(self.ancestor_fd)
            self.ancestor_fd = -1

    def __enter__(self) -> BoundOutputDirectory:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()


def _open_dir_nofollow(path: str, *, dir_fd: int | None = None) -> tuple[int, tuple[int, int]]:
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags, dir_fd=dir_fd)
    except OSError as exc:
        raise ValueError(f"cannot open directory safely ({path!r}): {exc}") from exc
    try:
        st = os.fstat(fd)
        require(stat.S_ISDIR(st.st_mode), f"bound descriptor is not a directory: {path!r}")
        return fd, (st.st_dev, st.st_ino)
    except Exception:
        os.close(fd)
        raise


def _check_existing_dir_targets(
    dir_fd: int,
    canonical_filenames: tuple[str, ...],
    protected_inodes: frozenset[tuple[int, int]],
) -> None:
    """Reject symlinks, non-regular entries, or protected hardlinks matching targets."""
    target_norm = {nfc_lower(name): name for name in canonical_filenames}
    for entry in sorted(os.listdir(dir_fd)):
        norm_entry = nfc_lower(entry)
        if norm_entry not in target_norm:
            continue
        try:
            est = os.lstat(entry, dir_fd=dir_fd)
        except OSError as exc:
            raise ValueError(f"cannot lstat existing output target {entry!r}: {exc}") from exc
        require(not stat.S_ISLNK(est.st_mode), f"existing output target is a symlink: {entry!r}")
        require(
            stat.S_ISREG(est.st_mode),
            f"existing output target is not a regular file (mode {oct(est.st_mode)}): {entry!r}",
        )
        require(
            (est.st_dev, est.st_ino) not in protected_inodes,
            f"existing output target is a hardlink to a protected repository file: {entry!r}",
        )


def bind_output_directory(
    repo_root: Path,
    raw_output_dir: str | os.PathLike[str],
    canonical_dir_rel: str,
    canonical_filenames: tuple[str, ...],
    protected_inodes: frozenset[tuple[int, int]],
) -> BoundOutputDirectory:
    """Validate containment/aliases and bind output dir (or nearest existing ancestor)."""
    resolved, ancestor, tail_parts = resolve_safe_path_with_tail(
        raw_output_dir, allow_nonexistent_tail=True
    )

    # Reject any '.git' path component anywhere in the requested output path
    for seg in resolved.parts:
        require(nfc_lower(seg) != ".git", f"output path touching .git rejected: {resolved}")

    # Check if resolved path (or any existing ancestor) is inside repo_root using samefile
    in_repo = False
    rel_inside_repo: list[str] = []
    cur = ancestor
    descended: list[str] = []
    while True:
        try:
            if os.path.samefile(cur, repo_root):
                in_repo = True
                rel_inside_repo = list(reversed(descended)) + list(tail_parts)
                break
        except OSError:
            pass
        if cur.parent == cur:
            break
        descended.append(cur.name)
        cur = cur.parent

    # Also check lexical NFC-lower containment in case repo_root itself had alias components
    if not in_repo:
        repo_parts_norm = [nfc_lower(p) for p in repo_root.parts]
        res_parts_norm = [nfc_lower(p) for p in resolved.parts]
        if len(res_parts_norm) >= len(repo_parts_norm) and res_parts_norm[: len(repo_parts_norm)] == repo_parts_norm:
            in_repo = True
            rel_inside_repo = list(resolved.parts[len(repo_parts_norm) :])

    is_canonical = False
    if in_repo:
        require(
            len(rel_inside_repo) == 1 and nfc_lower(rel_inside_repo[0]) == nfc_lower(canonical_dir_rel),
            f"non-canonical in-repo output directory rejected: {resolved}",
        )
        is_canonical = True
        canonical_target = repo_root / canonical_dir_rel
        # Re-resolve canonical target cleanly (handles missing figures/ or mixed-case alias)
        resolved, ancestor, tail_parts = resolve_safe_path_with_tail(
            str(canonical_target), allow_nonexistent_tail=True
        )

    # Verify ancestor is a non-symlink directory and bind via O_RDONLY | O_DIRECTORY | O_NOFOLLOW
    anc_fd, anc_dev_ino = _open_dir_nofollow(str(ancestor))
    try:
        if not tail_parts:
            _check_existing_dir_targets(anc_fd, canonical_filenames, protected_inodes)
    except Exception:
        os.close(anc_fd)
        raise

    return BoundOutputDirectory(
        ancestor_fd=anc_fd,
        ancestor_dev_ino=anc_dev_ino,
        ancestor_path=ancestor,
        tail_parts=list(tail_parts),
        target_path=resolved,
        is_canonical_figures_dir=is_canonical,
    )


def publish_bytes_atomic(
    bound_dir: BoundOutputDirectory,
    filename: str,
    data: bytes,
    protected_inodes: frozenset[tuple[int, int]],
) -> Path:
    """Publish bytes atomically using dir_fd-relative mkdir, O_EXCL staging, and os.replace."""
    require(
        type(filename) is str and "/" not in filename and filename not in ("", ".", ".."),
        f"invalid output filename: {filename!r}",
    )
    require(bound_dir.ancestor_fd >= 0, "bound output directory descriptor is closed")

    # Re-verify bound ancestor identity
    cur_st = os.fstat(bound_dir.ancestor_fd)
    require(
        (cur_st.st_dev, cur_st.st_ino) == bound_dir.ancestor_dev_ino,
        "bound output directory descriptor changed identity",
    )

    opened_fds: list[int] = []
    cur_fd = bound_dir.ancestor_fd
    try:
        for seg in bound_dir.tail_parts:
            require(seg not in ("", ".", "..") and "/" not in seg, f"invalid tail segment: {seg!r}")
            require(nfc_lower(seg) != ".git", f"refusing to create .git segment: {seg!r}")
            try:
                os.mkdir(seg, 0o755, dir_fd=cur_fd)
            except FileExistsError:
                pass
            next_fd, _ = _open_dir_nofollow(seg, dir_fd=cur_fd)
            opened_fds.append(next_fd)
            cur_fd = next_fd

        # Re-check targets right before staging
        _check_existing_dir_targets(cur_fd, (filename,), protected_inodes)

        # Find any existing case/Unicode alias of filename in cur_fd
        existing_alias: str | None = None
        norm_target = nfc_lower(filename)
        for entry in sorted(os.listdir(cur_fd)):
            if nfc_lower(entry) == norm_target and entry != filename:
                existing_alias = entry
                break

        # Stage into an O_CREAT | O_EXCL | O_NOFOLLOW temporary file inside cur_fd
        stage_name: str | None = None
        stage_fd = -1
        open_flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
        for _ in range(32):
            candidate = f".{filename}.tmp.{secrets.token_hex(8)}"
            try:
                stage_fd = os.open(candidate, open_flags, 0o644, dir_fd=cur_fd)
                stage_name = candidate
                break
            except FileExistsError:
                continue
        require(stage_fd >= 0 and stage_name is not None, f"failed to allocate staging file for {filename}")

        try:
            view = memoryview(data)
            written = 0
            while written < len(data):
                nbytes = os.write(stage_fd, view[written:])
                require(nbytes > 0, f"short write staging {filename}")
                written += nbytes
            os.fsync(stage_fd)
        except Exception:
            os.close(stage_fd)
            stage_fd = -1
            try:
                os.unlink(stage_name, dir_fd=cur_fd)
            except OSError:
                pass
            raise
        else:
            os.close(stage_fd)
            stage_fd = -1

        try:
            if existing_alias is not None:
                os.rename(existing_alias, filename, src_dir_fd=cur_fd, dst_dir_fd=cur_fd)
            os.replace(stage_name, filename, src_dir_fd=cur_fd, dst_dir_fd=cur_fd)
        except Exception:
            try:
                os.unlink(stage_name, dir_fd=cur_fd)
            except OSError:
                pass
            raise
    finally:
        for fd in reversed(opened_fds):
            os.close(fd)

    return bound_dir.target_path / filename
