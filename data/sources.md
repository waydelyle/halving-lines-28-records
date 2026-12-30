# Prior-Art Sources and Benchmark Provenance

All public literature, preprint servers, Zenodo records, and GitHub repositories below were checked through 30 December 2026 against the 28 integer point-set witnesses in `witnesses/` and `data/records.csv`.

## 1. Exact Small-n Values and Counting Conventions

- **OEIS A076523** (`https://oeis.org/A076523`): Covers **even sizes only**, indexed by `m` for `n = 2m`, with exact values through `2m = 26` (`1, 3, 6, 9, 13, 18, 22, 27, 33, 38, 44, 51, 57`). Contains no odd-size entries.
- **Abrego, Cetina, Fernandez-Merchant, Leanos, and Salazar**, *"On <= k-edges, crossings, and halving lines of geometric drawings of K_n"*, `arXiv:1102.5065` (`https://arxiv.org/abs/1102.5065`), Table 1: Primary source for exact odd `n = 27` (`h(27) = 96`) as well as `h(18) = 33` and `h(24) = 51`.
- **Jiang** (Dec 2026): `Hexagon 2612.09142v2` (`https://hexagonmath.org/2612.09142v2`), `Hexagon 2612.10105v2`, and `Hexagon 2612.10754v2`, establishing exact optima `h(28) = 63`, `h(30) = 70`, and `h(32) = 77`.
- **VerifyHash** (13 Dec 2026): `DOI: 10.5281/zenodo.25168218` (`https://doi.org/10.5281/zenodo.25168218`), providing explicit `n <= 32` halving-line witnesses including `n = 32, h = 77`.

## 2. Published Halving-Line and Pseudoline Tables (n = 34 to 100)

- **Bereg and Haghpanah**, *"New Algorithms and Bounds for Halving Pseudolines"*, CALDAM 2020 (LNCS 12016, open-access NSF PAR PDF `https://par.nsf.gov/servlets/purl/10196126`, page 11, Table 1) and *Discrete Applied Mathematics* 319 (2022), 194-206 (`DOI: 10.1016/j.dam.2021.05.029`, `https://www.sciencedirect.com/science/article/pii/S0166218X21002249`, Tables 1 and 2).
  - **Elsevier paywall caveat on odd-n Table 2 entries:** All even-`n` `PS_BH` values (`n = 28..100`) were directly re-verified against the open-access CALDAM 2020 Table 1 PDF. Odd-`n` `PS_BH` entries at `n = 35 (136)`, `59 (286)`, `65 (331)`, `95 (546)`, and `97 (558)` were cross-verified against Rodrigo et al., *Axioms* 14(1):62 Table 3 and *Axioms* 15(10):771 Remark 4. The remaining odd-`n` entries from *Discrete Applied Mathematics* 319 (2022) Table 2 (`n = 39, 41, 45, 69, 81, 83, 87, 93, 99`) sit behind Elsevier's paywall (HTTP 403) and could not be re-fetched directly from the publisher PDF during verification.
- **Rodrigo, Lopez, Magistrali, and Alonso** (Jan 2025): MDPI *Axioms* 14(1):62 (`https://www.mdpi.com/2075-1680/14/1/62`), reporting `h(35) >= 137`, `h(59) >= 286`, `h(95) >= 539`, and `h(97) >= 553` with explicit coordinates in Tables 1 and 2 (no separate `/s1` supplement exists).
- **Rodrigo, Lantaron, and Lopez** (15 Oct 2026): MDPI *Axioms* 15(10):771 (`https://www.mdpi.com/2075-1680/15/10/771`), reporting even `h(44) >= 116`, `h(72) >= 216`, `h(84) >= 266`, `h(96) >= 315` (via Proposition 4 two-point insertion) and odd `h(65) >= 331`, `h(73) >= 388` (via two-point deletion). The supplementary archive (`https://www.mdpi.com/article/10.3390/axioms15100771/s1`, `axioms-4560821-supplementary.pdf`, 3 pages) was downloaded and inspected in full; it contains only Mathematica verification/selection pseudocode and the explicit 67-point and 75-point sets attaining `h(65) >= 331` and `h(73) >= 388`, with no additional sizes or higher bounds.

## 3. Public Point-Set Repositories and Late-2026 Preprints

All 805 public integer point sets (`n >= 28`) across the repositories and Zenodo archives below were recounted for exact halving-line counts and scanned exhaustively over `d = 0..4` point deletions through 30 December 2026:

- **`daniel-munro/leaps-in-bounds`** (`https://github.com/daniel-munro/leaps-in-bounds`): All 523 upper-bound certificates in `certificates/rectilinear-crossing/` through 29 Dec 2026, including preserved copies of Aichholzer's TU Graz rectilinear crossing sets (last modified 26 May 2015) and late-Dec 2026 pull requests (`#894`, `#905`, `#924`, `#993`, `#997`, `#1003`, `#1009`). Joint Proposition-4 two-point insertion on `rectilinear-crossing-78-upper-529239.yml` (`h = 252`) yields a valid 80-point integer set with `h = 259 > 258`, which our `n = 80` witness (`h = 264`) still exceeds by `+5`.
- **`loopstudioapp/science`** (`https://github.com/loopstudioapp/science`) and **Loop** (`DOI: 10.5281/zenodo.24641243`, 29 Nov 2026): Five rectilinear crossing point sets (`n = 91, 96, 97, 98, 99`).
- **`Okidoki9903/unsolved-science`** (`https://github.com/Okidoki9903/unsolved-science`): `MATH-10168` and `MATH-10169`, including `aghilliotti` witnesses (`n = 72: 223`, `84: 273`, `96: 323`, and larger sizes up to `n = 192`).
- **`RyGuy108/conjecture-lab`** (`https://github.com/RyGuy108/conjecture-lab`; Shankar, `Zenodo 25500253` / `25646612`, Dec 2026): `h(34) >= 82` and `h(36) >= 90` derived by 4-point and 2-point deletions from Chappell's 38-point set (`docs/review-d/halving_lines_h34_82.json`).
- **VerifyHash** (`DOI: 10.5281/zenodo.25165444`, 13 Dec 2026): Rectilinear crossing point sets for `K_53` (`107,341` crossings) and `K_55` (`125,195` crossings).
- **Pullagurla** (`DOI: 10.5281/zenodo.25607898`, 24 Dec 2026): `K_67 <= 283,224` point set.
- **Xia** (`DOI: 10.5281/zenodo.25694535`, 27 Dec 2026): `K_65 <= 249,950` and `K_87 <= 828,123` point sets.
- **Additional RCN point-set archives scanned:** `rhyschappell/rcn-records` (`https://github.com/rhyschappell/rcn-records`), `pinetail-a/rcn-search` (`https://github.com/pinetail-a/rcn-search`, including `best/`, `seeds/`, and `logs/alt_seeds/`), and Zenodo records `23673452`, `23677013`, and `25132347`.

### Late-2026 Asymptotic and Related Preprints (Non-Anticipating for Finite n = 34 to 100)

- **Holmsen and Lee** (21 Dec 2026): *"A polynomial lower bound for halving pseudolines"*, `arXiv:2612.34200v1` (`https://arxiv.org/abs/2612.34200`). Proves `h~(n) >= (n/46)^(log 26 / log 13)` (`gamma ~ 1.2702`); purely asymptotic (yields 26 at `n = 46`, far below finite tables for `n <= 100`).
- **Gu** (24 Dec 2026): *"Almost-linear upper bounds for halving lines and planar k-sets"*, `Hexagon 2612.02442v3` / `DOI: 10.5281/zenodo.25601949`. Proves asymptotic upper bound `h(n) <= n^(1+o(1))`; provides no finite lower bounds for `n = 34..100`.
- **Sheffer** (29 Dec 2026): *"A new lower bound for the number of halving lines"*, `Hexagon 2612.11382v1`. Raises the asymptotic lower bound exponent from `(log n)^(1/2)` to `(log n)^(2/3)`; purely asymptotic (`N_1 >> 100`), no finite improvements at `n <= 100`.

## 4. Cleared Venue and Repository Checks

- **`Dingmao-wx/halving-cliques`** (`https://github.com/Dingmao-wx/halving-cliques`): Cloned and inspected in full (`README.md`, `paper/manuscript.tex`, `supplement/check_cliques.py`). Zero overlap with unrestricted `h(n)` lower bounds; the repository studies halving cliques and bounded interior-point counts `H_m(n)`, explicitly disclaims the unrestricted maximum halving-line problem, and provides only two `n = 22, h = 31` examples.
- **MDPI *Axioms* 15(10):771 supplement `s1`**: Downloaded and inspected in full (see Section 2 above); no hidden sizes or higher bounds.
- **`rStation`**: Searched directly across `halving`, `halving lines`, `k-sets`, `rectilinear crossing`, `A076523`, `pseudolines`, and `halving pseudolines`; zero planar halving-line or `A076523` records found.

## 5. Four-Point Orchard Search Benchmarks (Null Result Context)

- `iamtxena/erdos-101-partial` (`https://github.com/iamtxena/erdos-101-partial`)
- Erich Friedman's orchard planting table (`https://erich-friedman.github.io/packing/trees/`)
- Infinite Search Space orchard contest table (`https://infinitesearchspace.com/api/contest/orchard`)
- `dimkadimon/Orchard` (`https://github.com/dimkadimon/Orchard`)
- OEIS `A003035`, `A006065`, and `A172992`
