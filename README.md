# Twenty-Eight New Integer Point-Set Halving-Line Lower Bounds (n = 34 to 100)

Explicit general-position integer point sets establishing **28 new lower bounds** for the maximum number of planar halving lines `h(n)` across 18 even and 10 odd point-set sizes from `n = 34` to `n = 100`, together with **15 new live lower bounds** for the generalized pseudoline maximum `h~(n)`.

Every witness is verified in exact integer and exact rational arithmetic by two independent standard-library Python verifiers sharing no code (`2,040,327` nonzero `C(n, 3)` determinants, `76,749` pairs, `7,906` total halving lines), plus 4 positive controls and 8 hostile negative controls. These are finite computational lower bounds; none is claimed to be optimal, and all lie below known upper bounds.

![Twenty-eight new exact-integer halving-line lower bounds](figures/fig1_halving_records.png)

## Key Highlights

- **28 / 28 strict improvements** over all published straight-line tables, 805 collected public integer point sets, and exhaustive `d = 0..4` point deletions checked through 30 December 2026.
- **Standout margins:**
  - `h(96) >= 339`: **+12** over the best prior public set (`327` in `daniel-munro/leaps-in-bounds`), **+16** over `Okidoki9903/unsolved-science` (`323`), and **+24** over Rodrigo, Lantaron, and Lopez (*Axioms* 15(10):771, Oct 2026, `315`).
  - `h(78) >= 258`: **+6** over `252` (`leaps-in-bounds`).
  - `h(80) >= 264`: **+6** over existing public 80-point sets (`258`), and **+5** over the derived `h = 259` bar obtained by applying joint Proposition-4 two-point insertion (*Axioms* 15(10):771) to the public 78-point set `rectilinear-crossing-78-upper-529239.yml` (`h = 252`).
  - `h(72) >= 231`: **+5** over `226` (`leaps-in-bounds`), strictly leapfrogging Bereg and Haghpanah's pseudoline bound `229`.
  - `h(81) >= 450`: **+5** over `445` (`leaps-in-bounds`), strictly leapfrogging Bereg and Haghpanah's pseudoline bound `448*`.
- **Explicit 15 / 6 / 4 generalized pseudoline (`h~(n)`) split:**
  - Because every straight-line point set is a stretchable generalized configuration (`h(n) <= h~(n)`), the live generalized-configuration baseline prior to this dataset is `max(PS_BH(n), h_public(n))`.
  - All **15** sizes (`34, 35, 39, 41, 45, 48, 54, 58, 66, 69, 72, 81, 87, 93, 98`) establish **new live `h~(n)` lower bounds** (`n = 64` at `195` ties `PS_BH(64) = 195`).
  - **9** of those 15 sizes (`34, 35, 39, 41, 45, 54, 58, 66, 98`) had already been exceeded by 2025-2026 public straight-line sets (`h_public(n) > PS_BH(n)`).
  - **6** sizes (`48, 69, 72, 81, 87, 93`) cross Bereg and Haghpanah's 2020/2022 pseudoline table for the first time (`2` tie-breakers at `69` [`360 = 360* < 363`] and `87` [`490 = 490* < 492`], plus `4` strict leapfrogs).
  - **4** sizes (`48, 72, 81, 93`) **strictly leapfrog a strictly higher pseudoline-only lower bound**: `n = 48` (`132 < 133 < 135`), `n = 72` (`226 < 229 < 231`), `n = 81` (`445 < 448* < 450`), and `n = 93` (`535 < 536* < 537`).
  - **Elsevier *Discrete Applied Mathematics* 319 (2022) Table 2 paywall caveat (`*`):** All even-`n` `PS_BH` values (`n = 28..100`) were directly re-verified against Bereg and Haghpanah's open-access CALDAM 2020 Table 1 PDF (NSF PAR `10196126`, page 11). Odd-`n` entries at `n = 35 (136)`, `59 (286)`, `65 (331)`, `95 (546)`, and `97 (558)` were cross-checked against *Axioms* 14(1):62 Table 3 and *Axioms* 15(10):771 Remark 4; the remaining odd-`n` entries from DAM 2022 Table 2 (`39, 41, 45, 69, 81, 83, 87, 93, 99`) sit behind Elsevier's paywall (HTTP 403) and could not be re-fetched directly from the publisher PDF.

## Counting Convention and Small-n References

For `n` distinct integer points in general position (no three collinear), each unordered pair `{p, q}` defines a unique line; excluding `p` and `q`, let `(L, R)` be the numbers of remaining points strictly on the two open sides (`L + R = n - 2`):

- **Even `n = 2m`:** `{p, q}` is a halving line iff `(L, R) = (m - 1, m - 1)`.
- **Odd `n = 2m + 1`:** `{p, q}` is a halving line iff `{L, R} = {m - 1, m}` (each qualifying unordered pair is counted once, equivalent to `k`-edges for `k = floor((n - 2)/2)`).

**OEIS `A076523`** covers **even sizes only** (indexed by `m` for `n = 2m`, exact through `2m = 26`). Exact odd `n = 27` (`h(27) = 96`) as well as `h(18) = 33` and `h(24) = 51` are established in Abrego et al. (`arXiv:1102.5065`, Table 1). Exact even values `h(28) = 63`, `h(30) = 70`, and `h(32) = 77` are established by Jiang (`Hexagon 2612.09142v2`, `2612.10105v2`, `2612.10754v2`) and VerifyHash (`DOI: 10.5281/zenodo.25168218`).

## Summary Table of All 28 Verified Records

| n | Parity | Verified h(P) | Published | Public Bar (d<=4 del) | Margin | PS_BH | Pseudoline Class | Upper Bound | Symmetry |
|---:|:---:|---:|---:|---:|---:|---:|---|---:|---|
| 34 | even | **84** | 79 | 82 | +2 | 81 | New live `h~` (prior pub > BH) | 86 | order 3 |
| 35 | odd | **138** | 137 | 137 | +1 | 136 | New live `h~` (prior pub > BH) | 142 | none imposed |
| 39 | odd | **162** | 160 | 161 | +1 | 160* | New live `h~` (prior pub > BH) | 168 | order 3 |
| 41 | odd | **175** | 173 | 174 | +1 | 173* | New live `h~` (prior pub > BH) | 180 | none imposed |
| 45 | odd | **201** | 198 | 199 | +2 | 198* | New live `h~` (prior pub > BH) | 208 | order 3 |
| 48 | even | **135** | 129 | 132 | +3 | 133 | **Strict leapfrog over BH** | 146 | order 3 |
| 54 | even | **159** | 152 | 156 | +3 | 153 | New live `h~` (prior pub > BH) | 174 | order 3 |
| 58 | even | **171** | 165 | 170 | +1 | 169 | New live `h~` (prior pub > BH) | 193 | order 3 |
| 64 | even | **195** | 187 | 194 | +1 | 195 | Ties `PS_BH` | 225 | order 3 |
| 66 | even | **207** | 197 | 204 | +3 | 202 | New live `h~` (prior pub > BH) | 236 | order 3 |
| 69 | odd | **363** | 360 | 360 | +3 | 360* | **First cross of BH (tie-break)** | 396 | order 3 |
| 70 | even | **219** | 211 | 218 | +1 | 226 | Below `PS_BH` | 257 | order 3 |
| 72 | even | **231** | 216 | 226 | +5 | 229 | **Strict leapfrog over BH** | 268 | order 3 |
| 74 | even | **236** | 228 | 234 | +2 | 237 | Below `PS_BH` | 279 | none imposed |
| 76 | even | **246** | 237 | 243 | +3 | 253 | Below `PS_BH` | 291 | order 3 |
| 78 | even | **258** | 242 | 252 | +6 | 262 | Below `PS_BH` | 303 | order 3 |
| 80 | even | **264** | 250 | 258 (259**) | +6 (+5**) | 265 | Below `PS_BH` | 315 | none imposed |
| 81 | odd | **450** | 440 | 445 | +5 | 448* | **Strict leapfrog over BH** | 504 | order 3 |
| 83 | odd | **461** | 455 | 460 | +1 | 463* | Below `PS_BH` | 522 | none imposed |
| 84 | even | **279** | 266 | 277 | +2 | 282 | Below `PS_BH` | 339 | order 3 |
| 87 | odd | **492** | 482 | 490 | +2 | 490* | **First cross of BH (tie-break)** | 561 | order 3 |
| 90 | even | **306** | 290 | 304 | +2 | 312 | Below `PS_BH` | 376 | order 3 |
| 93 | odd | **537** | 521 | 535 | +2 | 536* | **Strict leapfrog over BH** | 621 | order 3 |
| 94 | even | **321** | 309 | 319 | +2 | 326 | Below `PS_BH` | 401 | order 3 |
| 96 | even | **339** | 315 | 327 | +12 | 345 | Below `PS_BH` | 414 | order 3 |
| 98 | even | **344** | 320 | 340 | +4 | 338 | New live `h~` (prior pub > BH) | 427 | none imposed |
| 99 | odd | **582** | 573 | 578 | +4 | 586* | Below `PS_BH` | 682 | order 3 |
| 100 | even | **351** | 328 | 349 | +2 | 366 | Below `PS_BH` | 440 | order 3 |

`**` At `n = 80`, joint Proposition-4 two-point insertion on `leaps-in-bounds` `rectilinear-crossing-78-upper-529239.yml` (`h = 252`) yields `h = 259 > 258`; our `n = 80` witness (`264`) still strictly improves that derived bar by `+5`.

![Halving-pair structure of n = 96 and n = 81](figures/fig2_standout_witnesses.png)

## Quick Independent Verification

Requires Python 3 (standard library only, zero external packages). From the repository root:

```sh
# 1. Verify SHA-256 checksums of every repository file
shasum -a 256 -c SHA256SUMS

# 2. Run the full end-to-end exact verification suite
#    (all 28 witnesses, 4 positive controls, 8 hostile negative controls)
python3 verification/run_verification.py

# 3. Verify any individual witness directly with both independent verifiers
python3 verification/verify_halving.py witnesses/n96_h339.txt 339
python3 verification/verify_halving_dual.py witnesses/n96_h339.txt 339
```

To compile and run the C++17 simulated-annealing solver source (`verification/halving_anneal.cpp`):

```sh
clang++ -O3 -std=c++17 verification/halving_anneal.cpp -o verification/halving3
mkdir -p out
W1=.5 W2=.25 W3=.1 CYC=50 ./verification/halving3 48 3 1 50 0.2 out 130
```

## Companion Null Result (Four-Point Orchard Searches)

During the broader campaign documented in [`data/dead_end_ledger.csv`](data/dead_end_ledger.csv), searches for four-point orchard configurations (`t_4(n)`, no 5 collinear) were also conducted and yielded **no new records** against live contest and literature tables. In particular, at `n = 40` over integer coordinates, a modular search tied `69` four-point lines mod `p`, while the lifted integer configuration in `Z^2` attained `68` (`margin = -1`); modular ties do not certify integer ties, and the orchard track is reported strictly as a null result.

## Repository Contents

- [`paper/MANUSCRIPT.md`](paper/MANUSCRIPT.md): Full technical report covering definitions, methods, exact verification, prior-art comparison, insertion/deletion analysis, late-2026 context, and withdrawn early constructions.
- [`data/records.csv`](data/records.csv): Machine-readable manifest of all 28 records, baselines, margins, pseudoline classes, symmetries, and witness SHA-256 hashes.
- [`data/dead_end_ledger.csv`](data/dead_end_ledger.csv): Complete 152-row ledger of every halving-line and orchard size attempted, positive/calibration controls, insertion/deletion checks, and withdrawn constructions (`h(P) = 90` at `n = 36`, `h(P) = 149` at `n = 37`, and early `h(P) = 225` at `n = 72`).
- [`data/sources.md`](data/sources.md): Complete bibliography, verified prior-art URLs/DOIs, late-2026 preprints, and resolved venue checks (`Dingmao-wx/halving-cliques`, MDPI *Axioms* 15(10):771 supplement `s1`, and `rStation`).
- [`witnesses/`](witnesses/): All 28 verified integer point-set witnesses (`n34_h84.txt` through `n100_h351.txt`) and 4 positive controls in [`witnesses/controls/`](witnesses/controls/).
- [`verification/`](verification/): Two independent exact Python verifiers (`verify_halving.py`, `verify_halving_dual.py`), full verification runner (`run_verification.py`), and C++17 annealer source (`halving_anneal.cpp`).
- [`figures/`](figures/): Publication-grade PNG figures (`fig1_halving_records.png`, `fig2_standout_witnesses.png`) and reproducible generator script (`generate_figures.py`).
- [`SHA256SUMS`](SHA256SUMS), [`.zenodo.json`](.zenodo.json), [`LICENSE`](LICENSE) (MIT).

## Citation

If you use these witnesses or verification tools, please cite this repository and the dataset metadata in [`.zenodo.json`](.zenodo.json) (Wayde Lyle, ORCID `0009-0002-3379-4540`, MIT License).
