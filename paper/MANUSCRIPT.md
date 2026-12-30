# Twenty-Eight New Integer Point-Set Halving-Line Lower Bounds (n = 34 to 100) and Fifteen Generalized Pseudoline Improvements

**Author:** Wayde Lyle (Independent, Isle of Man; ORCID `0009-0002-3379-4540`)  
**Date:** 30 December 2026  
**License:** MIT  

---

## Abstract

We present 28 explicit general-position integer point sets in `Z^2` establishing new lower bounds for the maximum number of planar halving lines `h(n)` across 18 even and 10 odd sizes in the range `34 <= n <= 100`. Every witness is verified with zero floating-point ambiguity by two independent pure-Python standard-library verifiers (exhaustive exact `C(n, 3)` orientation determinants cross-checked with an exact rotational sweep, plus an independent exact rational dual-arrangement sweep), checking `2,040,327` nonzero determinants across `76,749` pairs and `7,906` total halving lines. All 28 sets strictly improve every published straight-line lower bound and all counts obtained across 805 public integer point sets and their exhaustive `d = 0..4` point deletions through 30 December 2026. Headline improvements include `h(96) >= 339` (`+12` over the best prior public set and `+24` over the October 2026 *Axioms* lower bound), `h(78) >= 258` (`+6`), `h(80) >= 264` (`+6` over existing public 80-point sets and `+5` over a `259`-line witness constructed by joint Proposition-4 two-point insertion from the public 78-point set), `h(72) >= 231` (`+5`), and `h(81) >= 450` (`+5`). Fifteen sizes establish new live lower bounds on the generalized pseudoline maximum `h~(n)`: 9 had previously been surpassed by 2025-2026 public straight-line sets, 6 (`n = 48, 69, 72, 81, 87, 93`) cross Bereg and Haghpanah's 2020/2022 pseudoline table for the first time, and 4 (`n = 48, 72, 81, 93`) strictly leapfrog a strictly higher pseudoline-only lower bound. We also document companion null results from four-point orchard searches and all withdrawn intermediate constructions.

---

## 1. Definitions, Parity Convention, and Small-n Exact Values

Let `P` be a finite set of `n >= 4` distinct points in `Z^2` in **general position** (no three points collinear). Each unordered pair `{p, q}` of distinct points in `P` spans a unique line dividing `P \ {p, q}` into two open half-planes of cardinalities `L` and `R` with `L + R = n - 2`.

- **Even sizes (`n = 2m`):** `{p, q}` is a halving line if and only if `(L, R) = (m - 1, m - 1)`.
- **Odd sizes (`n = 2m + 1`):** `{p, q}` is a halving line if and only if `{L, R} = {m - 1, m}` (in either order). Each qualifying unordered pair is counted **once**, matching the `k`-edge definition for `k = floor((n - 2)/2)` used in Bereg and Haghpanah (2022) and Rodrigo et al. (*Axioms* 14(1):62, 2025; *Axioms* 15(10):771, 2026).

Let `h(P)` denote the number of halving lines of `P`, `h(n) = max_{|P|=n} h(P)` the straight-line maximum over general-position planar point sets, and `h~(n)` the corresponding maximum over simple generalized configurations (arrangements of pseudolines). Every straight-line point set is a stretchable generalized configuration, so `h(n) <= h~(n)` for every `n`.

**Precision on small-n exact references:**
- **OEIS `A076523`** indexes **even sizes only** by `m` for `n = 2m` and lists exact optima through `2m = 26` (`1, 3, 6, 9, 13, 18, 22, 27, 33, 38, 44, 51, 57`); it contains no odd-size entries.
- **Abrego, Cetina, Fernandez-Merchant, Leanos, and Salazar** (`arXiv:1102.5065`, Table 1) establish exact odd `h(27) = 96` as well as exact even `h(18) = 33` and `h(24) = 51`.
- **Jiang** (`Hexagon 2612.09142v2`, `2612.10105v2`, `2612.10754v2`, Dec 2026) and **VerifyHash** (`DOI: 10.5281/zenodo.25168218`, Dec 2026) establish the exact values `h(28) = 63`, `h(30) = 70`, and `h(32) = 77`.

---

## 2. Construction Method

All 28 witnesses were discovered by simulated annealing over integer coordinates bounded by `|x|, |y| < 2^22` (`verification/halving_anneal.cpp`). The search maintains exact angular neighbor orderings around every point in `O(n log n)` per move and evaluates an objective that awards weight `1` to halving lines and smaller positive weights (`W1, W2, W3`) to near-halving levels (`|2L - (n - 2)| <= 6`), smoothing local plateaus.

- **Order-3 lattice symmetry (22 of 28 witnesses):** Whenever `n mod 3 in {0, 1}`, imposing invariance under the unimodular order-3 integer map `(x, y) -> (-y, x - y)` (with `(0, 0)` fixed when `n mod 3 = 1`) cuts the search dimension by a factor of three and matches the three-winged geometry of high-halving-line configurations. Every one of the 22 witnesses labeled `order 3` in `data/records.csv` is strictly invariant under `(x, y) -> (-y, x - y)`.
- **Unconstrained search (6 of 28 witnesses):** Sizes `n = 35, 41, 74, 80, 83, 98` satisfy `n mod 3 = 2` and therefore admit no nontrivial orbit decomposition under `(x, y) -> (-y, x - y)` without a fixed point; these 6 witnesses were obtained by asymmetric annealing from random starts or asymmetric refinement of our own random-start sets at neighboring sizes.
- **Independent lineage:** None of the 28 witnesses descends from any public point set. A coordinate-overlap check against 803 normalized public integer point sets confirms that zero of our 28 witnesses share two or more exact `(x, y)` coordinate pairs with any public set.

---

## 3. Exact Verification Protocol and Controls

Every certificate is stored as plain ASCII decimal integer pairs (`x y`, one point per line) in `witnesses/` and indexed with SHA-256 checksums in `data/records.csv`.

1. **Primal exact-integer verifier (`verification/verify_halving.py`):** Loads arbitrary-precision Python integers, checks `n >= 4` and point distinctness, evaluates all `C(n, 3)` signed triangle determinants `D = x_i(y_j - y_k) + x_j(y_k - y_i) + x_k(y_i - y_j)` (rejecting any `D = 0`), accumulates pair side counts from determinant signs (Method A), and independently recomputes every pair's left count via an exact half-plane and cross-product rotational sweep (Method B). Both methods must match on every pair.
2. **Dual exact-rational verifier (`verification/verify_halving_dual.py`):** Shares no code with the primal verifier. Maps each point `(a, b)` after an orientation-preserving shear `(a, b) -> (Ka + b, b)` (`K = 2 max |b| + 1`) to its dual line `y = ax - b`, sorts all `C(n, 2)` crossing abscissae using exact `fractions.Fraction`, sweeps from `-infinity` to `+infinity`, rejects any triple crossing or non-adjacent swap, checks full order reversal, and tallies swaps at the middle level(s).
3. **Aggregate witness totals:** Across all 28 witnesses (`18` even, `10` odd; `2,008` total points; `76,749` unordered pairs), all **`2,040,327`** determinants are strictly nonzero (`min |D| = 2,695` at `n = 72`; `max |D| = 44,489,967,670,227` at `n = 76`; `max |coord| = 4,190,592` at `n = 93`), and both verifiers independently confirm all **`7,906`** halving lines (`28/28` exact match).
4. **Positive controls (`4/4` PASS):** Starting from random integer points, the annealer recovered four proved optima archived in `witnesses/controls/`: `h(18) = 33` (OEIS `A076523` / Abrego et al. Table 1), `h(24) = 51` (OEIS `A076523` / Abrego et al. Table 1), `h(27) = 96` (Abrego et al. `arXiv:1102.5065` Table 1; odd size, not in `A076523`), and `h(28) = 63` (Jiang `Hexagon 2612.09142v2`; VerifyHash `Zenodo 25168218`). In `data/dead_end_ledger.csv`, the `n = 28` run is labeled consistently as both a positive control and a calibration tie.
5. **Hostile negative controls (`8/8` rejected by both verifiers):** Tested via `verification/run_verification.py` on mutations of `witnesses/n34_h84.txt`:
   - Inflated claim (`85` vs `84`)
   - One point missing (`33` points)
   - Duplicate point (last point replaced by point `0`)
   - Collinear triple (point `2` replaced by `2*P_1 - P_0`)
   - 64-bit-overflowing shift (`x_0 -> x_0 + 2^60`, retaining claim `84`; determinants exceed `2^63 - 1`, handled exactly in arbitrary precision, dropping `h` to `68`)
   - Subtle coordinate shift (`x_5 -> x_5 + 128` in a grid up to `3,878,306`, dropping `h` from `84` to `83`)
   - Non-integer syntax (`1.0`)
   - Non-integer syntax (`NaN`)

---

## 4. Prior-Art Baseline, Point Deletions, and Joint Two-Point Insertion

To prevent overclaiming against unpublished or implied configurations, each candidate witness was compared against three progressively stricter baselines compiled through 30 December 2026:

1. **Published straight-line lower bounds:** Bereg and Haghpanah (CALDAM 2020; *Discrete Applied Mathematics* 319, 2022, 194-206), Rodrigo et al. (*Axioms* 14(1):62, Jan 2025), and Rodrigo, Lantaron, and Lopez (*Axioms* 15(10):771, Oct 2026).
2. **805 public integer point sets and exhaustive `d = 0..4` deletions:** All upper-bound rectilinear crossing-number point sets and explicit halving-line sets across `daniel-munro/leaps-in-bounds` (all 523 upper certificates through 29 Dec 2026, including preserved copies of Aichholzer's 26 May 2015 TU Graz sets and late-Dec PRs), `loopstudioapp/science` (`DOI: 10.5281/zenodo.24641243`), `Okidoki9903/unsolved-science` (`MATH-10168`/`10169`, `aghilliotti` witnesses), `RyGuy108/conjecture-lab` (Shankar, Zenodo `25500253`/`25646612`), `rhyschappell/rcn-records`, `pinetail-a/rcn-search`, `Axioms 14(1):62` Tables 1-2, and Zenodo records `23673452`, `23677013`, `25132347`, `25165444` (VerifyHash `K_53, K_55`), `25168218` (VerifyHash `n <= 32`), `25607898` (Pullagurla `K_67`), and `25694535` (Xia `K_65, K_87`). Recounting halving lines on every set and exhaustively testing all `d = 1, 2, 3, 4` point deletions defines the strict `hostile_bar_with_deletions` column in `data/records.csv`.
3. **One- and two-point insertions (correction at `n = 80`):** Sequential greedy `+1, +1` point insertion across 563 public sets did not raise the bar at any of the 28 sizes. However, **joint two-point insertion** via Proposition 4 of Rodrigo, Lantaron, and Lopez (*Axioms* 15(10):771, 2026) applied to the public 78-point set `daniel-munro/leaps-in-bounds/certificates/rectilinear-crossing/rectilinear-crossing-78-upper-529239.yml` (`h = 252`) produces a valid 80-point integer set in general position attaining **`h = 259 > 258`** (`+7` over `252`), strictly raising the derived 2-point extension bar at `n = 80` from `258` to `259`. Our verified `n = 80` integer witness attains **`h(80) >= 264`**, which strictly improves both the best existing public 80-point set (`258`, margin `+6`) and this joint Proposition-4 extension (`259`, margin **`+5`**). Dense Proposition-4 checks on `n = 32 -> 34` (reached `82`, below our `84`), `n = 56 -> 58` (reached `170`, below our `171`), and `n = 62 -> 64` (reached `193`, below `194` and our `195`) did not exceed the bar.

### Resolved Prior-Art Venue Checks and Late-2026 Context

All previously open prior-art checks were completed on 30 December 2026:
- **`Dingmao-wx/halving-cliques`** (GitHub): Cloned and inspected in full (`README.md`, `paper/manuscript.tex`, `supplement/check_cliques.py`). Zero overlap with unrestricted `h(n)` lower bounds; it studies halving cliques and bounded interior-point counts `H_m(n)` and contains only two `n = 22, h = 31` certificates.
- **MDPI *Axioms* 15(10):771 supplement `s1`** (`axioms-4560821-supplementary.pdf`, 3 pages): Downloaded and read in full; contains only Mathematica pseudocode and the explicit 67-point and 75-point sets attaining `h(65) >= 331` and `h(73) >= 388`, with no additional sizes or higher bounds.
- **`rStation`**: Searched directly across `halving`, `halving lines`, `k-sets`, `rectilinear crossing`, `A076523`, `pseudolines`, and `halving pseudolines`; zero planar halving-line records exist.
- **Late-2026 asymptotic breakthroughs (non-anticipating at finite `n = 34..100`):** Recent December 2026 preprints advance asymptotic bounds without improving finite tables for `n <= 100`: **Holmsen and Lee** (`arXiv:2612.34200v1`, `h~(n) >= (n/46)^(log 26 / log 13)`, yielding 26 at `n = 46`), **Gu** (`Hexagon 2612.02442v3` / `DOI: 10.5281/zenodo.25601949`, asymptotic upper bound `h(n) <= n^(1+o(1))`), and **Sheffer** (`Hexagon 2612.11382v1`, asymptotic lower-bound exponent `(log n)^(2/3)`).

---

## 5. Generalized Pseudoline Improvements: The 15 / 6 / 4 Split

Because `h(n) <= h~(n)`, the live generalized-configuration lower bound prior to this work is `max(PS_BH(n), h_public(n))`, where `PS_BH(n)` is the Bereg and Haghpanah (2020/2022) pseudoline lower bound. Across our 28 straight-line witnesses:

- **15 sizes establish new live `h~(n)` lower bounds** (`h(P) > max(PS_BH(n), h_public(n))`): `n = 34, 35, 39, 41, 45, 48, 54, 58, 66, 69, 72, 81, 87, 93, 98`. In addition, `n = 64` (`h(P) = 195`) ties `PS_BH(64) = 195`.
- **9 of those 15 sizes had already been surpassed by 2025-2026 public straight-line sets** (`h_public(n) > PS_BH(n)`): `34` (`82 > 81`), `35` (`137 > 136`), `39` (`161 > 160*`), `41` (`174 > 173*`), `45` (`199 > 198*`), `54` (`156 > 153`), `58` (`170 > 169`), `66` (`204 > 202`), and `98` (`340 > 338`).
- **6 sizes cross Bereg and Haghpanah's 2020/2022 pseudoline table for the first time:**
  - **2 tie-breakers** (`h_public = PS_BH < h(P)`): `n = 69` (`360 = 360* < 363`) and `n = 87` (`490 = 490* < 492`).
  - **4 strict leapfrogs** over a strictly higher pseudoline-only lower bound (`h_public < PS_BH < h(P)`):
    - `n = 48`: `132 < 133 < 135`
    - `n = 72`: `226 < 229 < 231`
    - `n = 81`: `445 < 448* < 450`
    - `n = 93`: `535 < 536* < 537`

**Elsevier *Discrete Applied Mathematics* 319 (2022) Table 2 paywall caveat (`*`):** All even-`n` `PS_BH` values (`n = 28..100`) were directly re-verified against Bereg and Haghpanah's open-access CALDAM 2020 Table 1 PDF (NSF PAR `10196126`, page 11). Odd-`n` `PS_BH` values at `n = 35 (136)`, `59 (286)`, `65 (331)`, `95 (546)`, and `97 (558)` were cross-verified against *Axioms* 14(1):62 Table 3 and *Axioms* 15(10):771 Remark 4. The remaining odd-`n` entries from Elsevier DAM 2022 Table 2 (`39, 41, 45, 69, 81, 83, 87, 93, 99`) could not be directly re-fetched from Elsevier's paywalled PDF (HTTP 403) and are marked with `*`.

---

## 6. Withdrawn Intermediate Constructions and Companion Null Results

All intermediate constructions superseded or anticipated during prior-art checking were withdrawn and are documented transparently in `data/dead_end_ledger.csv` using point-set notation `h(P)` or lower-bound notation `h(n) >= k`:

- **Withdrawn halving-line constructions:**
  - `n = 36`, `h(P) = 90` (`h(36) >= 90`): surpassed published `84`, but already publicly implied by 2-point deletions (`RyGuy108/conjecture-lab`, 22 Dec 2026).
  - `n = 37`, `h(P) = 149` (`h(37) >= 149`): implied by deleting 3 points from a public 40-point set.
  - Early `n = 72`, `h(P) = 225` (`h(72) >= 225`): beat published `216`, but fell below a public 72-point set with `226`; later superseded by our final verified witness establishing `h(72) >= 231`.
- **Companion four-point orchard (`t_4(n)`) searches (null result):** Searches for four-point lines (no 5 collinear) over both real algebraic and integer lattices beat zero live contest or literature records (earlier candidate counts at `n = 34, 35, 36, 40, 41, 48` exceeded stale OEIS `A172992` entries but not the live Infinite Search Space orchard contest table and were withdrawn). At `n = 40` over `Z^2`, a modular search tied `69` four-point lines mod `p`, whereas the lifted integer point set achieved `68` (`margin = -1`); modular ties do not certify integer ties.

---

## 7. Limitations

- **Finite computational lower bounds only:** These 28 witnesses provide explicit finite data points for `n = 34..100` without proving optimality or changing asymptotic exponents.
- **Small margins on several rows:** Seven sizes (`n = 35, 39, 41, 58, 64, 70, 83`) sit at a `+1` margin over the current public bar and may be overtaken by future searches.
- **Non-exhaustive calibration:** In calibration runs on proved even optima `n = 30` (`h(30) = 70`) and `n = 32` (`h(32) = 77`), the annealer reached `69` and `75` respectively, confirming that stronger constructions likely remain within `n = 34..100`.

---

## 8. Figures

- [`figures/fig1_halving_records.png`](../figures/fig1_halving_records.png): Even (`18`) and odd (`10`) panel comparison of all 28 verified witnesses against published straight-line bounds, live public point-set bars (including `d <= 4` deletions and the `n = 80` Proposition-4 `+2` insertion tick at `259`), and the 15 / 6 / 4 pseudoline split.
- [`figures/fig2_standout_witnesses.png`](../figures/fig2_standout_witnesses.png): Halving-pair graphs of the standout order-3 witnesses `n = 96, h(P) = 339` and `n = 81, h(P) = 450` in the 120-degree isometric chart (with radial compression `r^0.42` applied after exact verification for visual clarity only).

---

## 9. References

Full URLs, DOIs, and verification notes for all cited works are listed in [`data/sources.md`](../data/sources.md).
