# Strategy Artifacts And Metric Semantics

Apply each artifact's declared schema and window. Missing or null values remain unavailable.

## Primary Evidence

- `get_strategy_backtest` provides Run state and its exact immutable `strategy_id`.
- `get_strategy` provides `strategy.specification` and the ordered members
  for the frozen definition; retained artifacts provide effective execution parameters.
- `get_strategy_backtest_artifact` with `summary` and `performance` provides headline result metrics.
- Equity and drawdown curves show path dependence, concentration, and recovery.
- Turnover and exposure curves show implementation intensity and neutrality through time.
- Attribution and signal-return curves can support mechanism claims only when actually included.
- Orders and trades are execution evidence, not substitutes for the canonical run snapshot.

Artifacts and analysis data return weekly level curves by default (monthly beyond two years);
returns, turnover and other per-period series stay daily. Request `resolution: "daily"` only when a
daily detail decides a claim, and `format: "columnar"` for tables. Request analysis-data pages of
at most 200 points; a 500-point daily decile page is about 70,000 characters.

For an owned Run, read the tested hypothesis and targets with `list_research_notes` using the
Run's `strategy_version` (its `strategy_id`) as `subject`. It returns the version's own notes and
the notes about each of its Runs, which carry `run_id`; use the version-level notes and those whose
`run_id` is the analyzed Run. End with `record_research_conclusion` on that `strategy_run`; the
server files it under the version with `run_id`. Publication evidence has no notebook entry.

## Return, Drawdown, Funding, And Fees

- Compare return, Sharpe, Sortino, drawdown, and fees over the same declared period.
- Rank two Strategy versions only on Runs with the same exchange, window, and comparable execution
  rules (`rebalance_bars`, `ranking`, `liquidity`, `weighting`). When any of those differ (such as
  daily vs multi-day rebalancing, or custom vs equal weights), state every difference explicitly
  instead of attributing the performance gap to factor selection alone.
- Note sign and unit conventions across artifacts: `summary.metrics.max_drawdown_pct` (percent) and
  `performance.portfolioStatistics.drawdown` (fraction) report positive drawdown magnitudes, whereas
  `drawdown_curve` reports signed negative percentages. Always state the sign and unit.
- A high return with concentrated time contribution or slow drawdown recovery is less robust than
  an evenly distributed path with the same headline return.
- Compare `funding_net_cash_flow` (in `summary.metrics`) and `total_fees` against net profit
  (`end_equity - start_equity`):
  - Funding cash flow is signed received-minus-paid and remains separate from total fees; it is
    already reflected in net equity, so never add it to equity a second time.
  - When `funding_net_cash_flow` accounts for a substantial share of net profit, distinguish
    funding-carry contribution from price-return contribution and cross-check it against
    `style_funding` exposure in `attribution` / Chart 3.
  - When `total_fees` consumes a large share of net profit, evaluate whether `rebalance_bars` is too
    fast for the members' `turnover_bucket`s.

## Strategy Turnover

- Strategy daily turnover is single-sided: `sum(abs(delta weight)) / 2`.
- Take actual executed daily turnover from `summary.metrics.turnover_pct` (percent),
  `performance.portfolioStatistics.portfolioTurnover` (fraction), and the `turnover_curve` artifact.
  On multi-day rebalance Strategies (`rebalance_bars > 1`), do not rely on Chart 6 alone for
  executed daily turnover (see [Six-chart diagnostics](six-chart-diagnostics.md)).
- Factor cross-sectional turnover uses a different convention without `/2`. Name the convention
  before comparing the two.
- Interpret turnover with rebalance bars, modeled fees, signal persistence, and realized breadth.

## Composition

- Read the members from `strategy.library_factors` returned by `get_strategy`: each names its
  `library_number` and `direction`. Read their cards with `list_strategy_library_factors` and those
  `library_numbers`. An earlier definition lists `strategy.factor_references` instead: the Family
  `factor_family_id`, the immutable Factor `factor_id` and its evidence run `factor_run_id`.
- For `library_factors` Strategies, member evidence comes from each entry's library card (`grade`,
  `composite_sharpe`, `style_exposure`, `turnover_bucket`) and `direction`, together with Strategy
  artifacts, six-chart data, and controlled runs.
- Read weighting from `strategy.specification.weighting`: `mode: equal` means equal Factor
  weighting; `mode: custom` uses the returned positive `weights` in member order. If the inert
  `code` artifact is explicitly inspected, a `direction: "reverse"` member appears with a negated
  weight (e.g., `weight=-0.3 (direction=reverse, weight negated)`); treat that as the executed sign
  inversion for `direction: "reverse"`, not as a negative weight input.
- Read actual Top/Bottom selection from `strategy.specification.ranking`, and direction and
  rebalance choices from that same immutable specification. Missing fields stay unknown.
- Do not expect a Run-level `composition` or `parameters.ranking` wrapper.
- Library card `composite_sharpe` and Strategy backtest `sharpe` are different measures (different
  window, execution, fees/funding, rebalance cadence, breadth, and combination); a gap between them
  is expected, not an error.
- The factor list and standalone card grades alone do not prove each member's marginal contribution:
  a higher-grade card can still reduce Strategy Sharpe or raise drawdown when its tilts are
  redundant, and only a controlled leave-one-out run (`relation: "control"`) establishes whether a
  member helped or hurt.
- Do not infer correlations, ablations, or standalone factor quality from Strategy-level returns.

## Scope Labels

- `IS` means in-sample.
- `OOS` means a separately declared out-of-sample scope.
- `ALL` combines available scopes and includes IS; it is not pure OOS.
- Historical `OOS` is still a backtest. Do not claim out-of-sample improvement when selection and
  evaluation reuse the same sample.
- Always report the exact artifact label and window rather than upgrading the scope in prose.
