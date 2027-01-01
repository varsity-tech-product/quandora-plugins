# Factor Metric Semantics

Apply the artifact's own schema and labels first. Use these rules when the matching metric is
present; never synthesize a missing value.

## Factor Health And Applicability

`health_check` is the Factor Card section on how complete and usable the Factor's own values are, not
a prediction score or a standalone analysis capability. Read the complete available block before
interpreting performance:

- `passed`, `message`, and `failed_metrics` describe the recorded outcome;
- `metrics` contains the observed values;
- `window`, when present, declares the calculation period;
- `coverage_basis` identifies the coverage denominator convention.

Report the recorded outcome with the observed values, and do not recompute Health from a projected
card. Interpret common metrics only when the artifact declares the corresponding field and scope:

- `null_ratio`: NaN cells divided by active cells;
- `zero_ratio`: exact-zero cells divided by active cells;
- `coverage_ratio`: valid cells divided by active cells at each timestamp, then averaged over
  timestamps with active cells; zero values still count as covered;
- `outlier_ratio_3sigma`: values more than three cross-sectional standard deviations from the mean,
  divided by valid cells and averaged over calculable timestamps.

Interpret the exact basis from the artifact and applicable contract. Under an `active_universe`
basis, a symbol can remain active between its first and last valid values, so intentional NaNs from
an intermediate liquidity or applicability filter can still reduce Health coverage.

Treat absent Health or `passed=null` as not run or unknown evidence, never as pass. Continue other
analysis, but state the evidence gap. Compare Health results only when window, active-universe
definition, and missing-value handling match.

Do not substitute `coverage_mean` for `health_check.metrics.coverage_ratio`. The former may use a
different universe denominator or time aggregation. Report both with their exact labels when both
are present.

## Return And Drawdown

- Cross-sectional net return is the portfolio return after the artifact's modeled fees and costs.
- When the artifact declares the standard `cs_return` convention, it is annualized as
  `365 * mean(net_r)`. Do not apply that formula to an undeclared or differently versioned field.
- `cs_max_drawdown` is a signed negative drawdown computed from log NAV. A more negative value is a
  deeper drawdown; do not silently convert it to a positive magnitude.
- Compare Sharpe, return, and drawdown over the same declared window. Do not mix metrics from
  different scopes or windows.
- Rank two Factor versions only on runs at the same forward horizon (`fwd_period`). When the
  horizons differ, state the difference instead of ranking them. A horizon test compares runs of
  one version and names the horizon as the changed condition.

## Turnover

- Factor cross-sectional turnover is `mean(sum(abs(delta weight)))`.
- It is not divided by two. Name that convention whenever you compare it with a turnover that is.
- High turnover is evidence of implementation pressure, not proof that realized performance will
  fail. Test fee sensitivity and signal smoothing as controlled experiments.

## Signal Persistence

- `factor_autocorr_lag1` is the lag-one Pearson correlation of the daily cross-sectional
  equal-weight signal mean.
- Fewer than ten valid days produces null, not zero.
- High persistence can support lower turnover but can also indicate slow-moving style exposure.
  Interpret it with the charts and factor mechanism.

## Cross-Sectional Evidence

- Group ordering and spread matter more than a single headline score.
- In `group_nav` and `daily_returns`, `g1` is the long quintile (highest oriented signal) and `g5` the
  short quintile (lowest). `group_nav` records cumulative log returns.
- `long_short` is the oriented `g1` minus `g5` spread; `long_average` is `g1` minus the equal-weight
  cross-sectional average. A positive `long_short` with a flat or negative `long_average` means that
  the spread comes from the short leg.
- Monotonic group returns support an ordering mechanism. A U-shaped or unordered profile, or a result
  driven by one extreme group or one isolated episode, is more fragile.
- `cs_sharpe`, `long_short` and `g1..g5` are already on the evaluated side; do not turn them again.
  `factor_direction` is `positive` for the raw signal and `reverse` for its opposite. Compare it with
  the authored thesis: `reverse` on a thesis that predicted a positive signal contradicts that thesis.
- `simulation_daily_pnl` splits each day into `gross_r`, `turnover`, `cost` and `net_r`; use it with
  `group_nav` to separate signal behavior from cost.
- `profile` (`get_factor_backtest_chart_data` with `section: "profile"`) holds `profile_primary`,
  `wpcc_mean`, `ic_decay_lag` and `factor_autocorr` across lags, also when the card's `ic_decay` is
  `{}`.
- `cs_branch.simulation` holds `sharpe`, `return`, `max_drawdown`, `turnover`, `fitness` and `margin`.
  When `ts_skipped` is true, null `ts_*` and `composite_*` fields are expected.
- Small or irregular daily cross sections reduce confidence in quantile and correlation evidence.

## Grade And Score

Read three parts of the card separately: `health_check` (the Factor's own values), `cs_success`,
`status` and `cs_fail_reasons` (outcome and failure categories), and `grade` with `grade_score`.

- Grade or score is QuantAI-relayed evidence, not a promotion decision, research approval, or
  guarantee of robustness.
- Keep `grade_score` separate from the final `grade`: a final F does not prove that Sharpe, IC, or
  `grade_score` was poor.
- `cs_fail_reasons` returns up to four categories: insufficient predictive power, signal stability,
  historical effectiveness, or cross-period stability. Name them, then explain each one with this
  Factor's own metrics and charts.
- State that Health caused a failure only when an authoritative field, such as `cs_fail_reasons`,
  says so.
- A passed Health Check covers the completeness of the Factor's values only; it says nothing about
  predictive power or stability.
- Explain the underlying metrics and evidence gaps instead of treating the grade as the conclusion.
