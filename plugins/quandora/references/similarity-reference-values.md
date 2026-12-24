# Similarity reference values

Use only statistics with status `ok`. Similarity tools require completed attempt-1 runs; preserve
failed or unsupported runs as evidence gaps rather than retrying an ineligible comparison.

Use the absolute mean daily Spearman correlation of Factor values (`value_abs`), which treats a
reversal as the same signal. Long-short return sign is reserved for hedge reasoning.

| Reference | Value | Interpretation |
| --- | --- | --- |
| Same signal | absolute value correlation >= 0.9 | Repeated signal |
| Related | 0.7 <= absolute value correlation < 0.9 | Related signal |
| Distinct | absolute value correlation < 0.7 | Distinct signal |
| Grouping cut | `max_distance: 0.3` with `metric: "value_abs"` | Every pair in a cluster is at least related |

These reference values come from one staging owner's 780 pairs with every statistic `ok`: 606
pairs had absolute value correlation below 0.3, only 13 were between 0.5 and 0.8, and 83 were at
least 0.8 (63 at least 0.9). Among the last 63, absolute IC-curve correlation had median 0.97 and
minimum 0.83. These are research defaults, not server admission rules. If another threshold fits
the goal better, state its value and reason in the decision's note.

The same reference values apply to a comparison with an official Factor. They were measured on
owned pairs only, so say so when an official comparison decides something.
