# Replicating What net positions miss in interest rate futures

## Offline run

Use Python 3.12 with the standard library. The reference run used CPython 3.12.14. From the package directory run

```text
python verify.py
```

The check reads the data, reconstructs each endpoint book, and compares the recalculated weekly values and exhibits with the supplied files. It leaves the package unchanged. Python assertions must be active. A complete run ends with `All checks passed.`

To regenerate the exhibits in a working copy, use

```text
python verify.py --write
xelatex -no-shell-escape -halt-on-error paper.tex
xelatex -no-shell-escape -halt-on-error paper.tex
```

Repeat the last pass if the references change. The PDF uses Times New Roman, TeX Gyre Termes Math, TikZ and the other packages in the TeX preamble. The text, plot and tables can be reproduced without any market subscription or API key. PDF timestamps and font subset names can vary.

## Public observations

[Historical Compressed Data](https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalCompressed/index.htm) is the public CFTC source. We take the **Traders in Financial Futures, Futures Only** annual text files and use only the numerical fields, date and contract code specified in `source.py`. See the [TFF definitions](https://www.cftc.gov/sites/default/files/idc/groups/public/%40commitmentsoftraders/documents/file/tfmexplanatorynotes.pdf) and the [CFTC notes on concentration](https://www.cftc.gov/MarketReports/CommitmentsofTraders/ExplanatoryNotes/index.htm). The CFTC supplies the aggregate observations. The study author is responsible for the analysis and simulated allocations.

| Archive retrieved 15 December 2026 | SHA-256 of the original zip |
|---|---|
| [2025](https://www.cftc.gov/files/dea/history/fut_fin_txt_2025.zip) | `2ea0cda6395f7dd6501c27422be3763e1f2f5b41b768cfd36b871f092a07d438` |
| [2026](https://www.cftc.gov/files/dea/history/fut_fin_txt_2026.zip) | `34f177b0d65248eec3c1676092181632167318e955b6ff7204c353befe5c052b` |

The supplied `observations.csv` freezes 909 public rows ending on 8 December 2026. The extract is sorted by reporting date and code. Its SHA-256 after LF normalization is `ed5f789ffa395768416c2128588a24a2e56e0dd1f090dc2af18da44aa1d8f781`. Dates are as reported. There is no interpolation. The contract-code field must be read as text to preserve leading zeros.

| CFTC code | Contract |
|---|---|
| 042601 | Two-year Treasury note |
| 134741 | Three-month SOFR |
| 044601 | Five-year Treasury note |
| 043602 | Ten-year Treasury note |
| 043607 | Ultra ten-year Treasury note |
| 020601 | Treasury bond |
| 020604 | Ultra Treasury bond |
| 045601 | Federal funds |
| 134742 | One-month SOFR |

To compare the distributed extract against the CFTC site, run `python source.py`. To use local copies named `2025.zip` and `2026.zip`, run `python source.py --local FOLDER`. Adding `--write` replaces the extract, so use a separate directory for updated data. As observations accumulate, archive hashes may change while the selected rows remain unchanged. The cut-off applies before extraction. A revision to a selected field will fail the comparison.

## Earlier comparison sample

The supplementary file `earlier.csv` freezes 2,349 observations from 2020 through 2024 for the same nine codes. Its normalized SHA-256 is `b120daf57a9060d5c9ead7106300d7601a2d127af22b1bfa92464779128b2d4a`. The annual ZIP names follow the CFTC URL pattern shown above. Original ZIP digests are in `history.py`. Run `python history.py` or `python history.py --local FOLDER` to compare the original files against the frozen extract. The earlier comparison is descriptive, using the elementary missed-volume inequality and assignment cap. The integer endpoint analysis applies to the 909 observations for 2025 and 2026.

## Weekly outputs

Each row of `weekly.csv` uses the same date and code as its source observation.

| Column | Definition |
|---|---|
| `paired` | Total reported spreading positions, one unit per matched pair |
| `complete` | One if all twelve class counts are present, otherwise zero |
| `M_lower`, `M_upper` | Lower and upper bounds for the largest trader's matched quantity |
| `missed_floor` | Lower bound for matched quantity outside the two top-eight net lists |
| `prefix_lower` | Lower bound obtained only from cumulative gross-minus-net gaps at four and eight |
| `gross_only_upper` | Smaller gross top-four upper limit capped at total pairs |
| `leader_cap` | Larger of the two upper bounds on the net leaders' paired quantities from the top-eight percentages |
| `missed_floor_wide` | Lower bound with a reporting half-width of 0.10 percentage points |
| `strict_*` | Corresponding main bounds with both rounding ties excluded |
| `simple_lower`, `simple_upper`, `simple_missed` | Initial formulas from Section 2 |
| `assignment_cap` | Ceiling for a single omission when maximizing the assigned gross quantity |
| `seats_d`, `long_seats_d` | Total and long-side reserve places with threshold 1/d, d = 3, 4, 5 |
| `loss_d`, `net_floor_d` | Upper directional loss and lower baseline used to compute retention |

All amounts are counts. Divide the reported endpoint by `paired` before taking an unweighted median of weekly shares. The paper uses the usual average of the two central values for even samples. The threshold test is the strict integer inequality `2 * missed_floor > paired`.

All 909 observations have separate witnesses for the three main endpoints and their strict counterparts. Of these, 487 contain one or more suppressed counts. Periods in the original observations stay intact. In a witness a suppressed count must belong to the permitted range from zero to three. The books are synthetic, with anonymous labels. The wider intervals yield inequalities only.

## Rebuilding and auditing the certificates

1. `books.py` converts tenths of a percentage point into integer bands. Its leading rows use balanced or tilted divisions and a greedy class assignment.
2. `joint.py` adds the cross-side and class restrictions. It enumerates count arrays using the two gross counts, the number of distinct traders and class-level participation limits. The arrays only need to include every possible allocation.
3. For 25 of the 2,727 primary endpoints, `heads.json` replaces the greedy proposal. Keys are the report date, six-character market code and endpoint. Values are [class counts, leading rows, limits]. Each row contains the class index from 0 through 3, residual long, residual short and pairs. The limits are two directional ceilings, two gross ceilings and a pair ceiling for the remaining traders. Candidate rows came from trying different overlaps of the two lists, integer linear searches using SciPy 1.15.3 and class assignments. The supplied integers are the certificates. They are checked as untrusted inputs. No optimizer is needed for reproduction. A failed proposal on another report would leave attainment open.
4. `tail.py` subtracts these rows, computes the residual overlap frontier and assigns the remaining integer quantities by the recursion in Section 5.
5. `audit.py` independently sorts and sums all entries. It checks the percentages directly, all aggregate quantities and counts, the eighth-to-ninth net gaps and a three-group clearing matrix. The high book must put an omitted trader at the upper limit. `second.py` uses decimal arithmetic, a weaker count relaxation and direct enumeration of overlap sizes. It agrees on all three endpoints for every main report under each band convention.
6. `screen.py` implements both policies. `review_tests.py` checks each gross assignment against a dynamic program for the optimal two-quota value. An optimum exists within the union of the first sixteen names on each gross side. A chosen name below that rank on its assigned side can be replaced by an unused name among those sixteen. Tests cover the directional sum, paired coverage, single omissions, protected leaders and all three thresholds.
7. `checks.py` runs finite comparisons on the rank and tail formulas. `review_tests.py` adds small exhaustive assignments and reproducibly generated cross-side examples.
8. `verify.py` regenerates the tables, figure and weekly outputs. Another 48 books cover the 16 reports whose integer bands change under strict rounding. Other reports have identical admissible totals under both tie conventions. Lower retention guarantees in Table 3 are rounded down.

The three source files `paper.tex`, `joint.tex` and `screen.tex` form a single article, which also reads `tables.tex` and `figure.tex`. The file `verification.txt` records a clean offline run. The public aggregates omit actual trader identities and expiry portfolios. Neither cash calls nor trading strategies are estimated.

## Relation to public implementations

A public search on 15 December 2026 covered the CFTC definitions, studies of gross and net futures concentration, spreading pressure, partial identification from rank totals and concentration bounds from censored data. References and their roles appear in the paper. A GitHub repository search covered names, descriptions and README files with combinations of `CFTC`, `spreading`, `top 8`, `gross`, `net`, `spread concentration` and `partial identification`. Examples checked include [cot_reports](https://github.com/NDelventhal/cot_reports), [cotmetrics](https://github.com/mspinola/cotmetrics), [COT Research Lab](https://github.com/tramee2109/COT) and [COT Analyzer](https://github.com/vdq-leo/cto_analyze). The inspected descriptions concern data access, reported concentration fields and trading indicators. We found no equivalent joint endpoint and integer completion procedure in that search. The comparison is limited to public material inspected by that date.
