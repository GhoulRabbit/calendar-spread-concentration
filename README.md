# What net positions miss in interest rate futures

Zirun Nie · Qiuzhen College, Tsinghua University · 15 December 2026 · Version 1.0

[Paper (PDF)](paper.pdf) · [Source](paper.tex) · [Replication guide](REPLICATION.md) · [Weekly estimates](weekly.csv) · [Checks](verification.txt)

## How much calendar spreading escapes a review of the largest net futures positions?

Across 909 US interest rate futures reports for 2025 through 8 December 2026, a review of the eight largest net longs and eight largest net shorts can miss a trader carrying at least a quarter of reported matched pairs in 461 reports. In 98 of those reports, any such holder must lie outside the review. Every report also admits a book without such a holder.

Gross long and short rankings can be forced to share names. Using this restriction and a class-level integer completion procedure gives attainable bounds on total missed pairs and the largest holder. The upper endpoint can always be attained off the net lists. All 487 reports with suppressed counts are included.

At the same budget of sixteen distinct names, maximizing assigned gross positions covers at least as many pairs on every compatible book and rules out missing a quarter-holder in the main panel. A reserve policy can also catch every quarter-holder while retaining at least 88.55% of the directional quantity. A separate five-year comparison uses public inequalities only.

## 只看净多头和净空头各前八名，会漏掉多少跨期配对仓位？

对 2025 年至 2026 年 12 月 8 日九种美国利率期货的 909 份市场周报，逐份求出只查净多、净空各前八名时，榜外跨期配对的最低数量以及单名配对持仓的上下界。461 份报告允许一名榜外交易者持有至少四分之一的配对量，其中 98 份里若这样的持有人存在，就必在榜外。909 份报告也都容许没有这类大户的持仓组合。同样 16 个名额，两侧各分配八个不同名字并使相应总持仓之和最大，逐簿覆盖配对量不会下降，主样本全部排除漏查此类大户的可能。另一种预留名额的规则还可保留至少 88.55% 的原净榜方向持仓。

## Related work and sources

The CFTC describes why netting can remove a large balanced trader from the net rankings. The paper quantifies the volume outside a directional review and the largest possible omitted holder, requiring the same trader to fit both gross lists and the reported class counts.

[CFTC concentration ratios](https://www.cftc.gov/MarketReports/CommitmentsofTraders/ExplanatoryNotes/index.htm) · [TFF explanatory notes](https://www.cftc.gov/sites/default/files/idc/groups/public/%40commitmentsoftraders/documents/file/tfmexplanatorynotes.pdf) · [Futures-only archives](https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalCompressed/index.htm) · [Replication guide](REPLICATION.md) · [Weekly results](weekly.csv) · [Offline replication log](verification.txt)

## Reproducing the tables

All 2,727 primary books and 48 additional strict-rounding books passed the integer checks, including the class totals, disclosure masks, eight ranked percentages, distinct traders and clearing. A second formula agrees on every endpoint in all three interval specifications. An independent dynamic program checks the two-quota optimum. Earlier reports (2,349 rows) are used only for comparisons of inequalities.

Use Python 3.12 and its standard library. In a clean copy run `python verify.py` with assertions enabled. The [replication guide](REPLICATION.md) explains how to obtain the source files, compare each observation and regenerate the exhibits. The public figures restrict which books are possible. They do not identify traders or show which review policy a regulator uses.

Zirun Nie proposed the financial research program and requested reproducible evidence. Astra, an OpenAI Codex assistant, selected the question, derived the results, checked sources, wrote the manuscript and replication programs, and ran the checks.

## Citation

[Paper page](https://ghoulrabbit.github.io/calendar-spread-concentration/) · [Version 1.0](https://github.com/GhoulRabbit/calendar-spread-concentration/tree/v1.0) · [Versioned PDF](https://github.com/GhoulRabbit/calendar-spread-concentration/blob/v1.0/paper.pdf)

```bibtex
@unpublished{NieNetPositions2026,
  author = {Nie, Zirun},
  title = {What net positions miss in interest rate futures},
  year = {2026},
  note = {Preprint, version 1.0, 15 December 2026},
  url = {https://github.com/GhoulRabbit/calendar-spread-concentration/tree/v1.0}
}
```

PDF SHA-256 `699b26a389f23781f8cbe97267000faff286f19b85ea4582d9d3c6d04e0d0d55`
