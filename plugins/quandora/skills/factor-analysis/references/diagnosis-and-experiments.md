# Factor Diagnosis And Experiments

Start with evidence, then explain mechanisms. Avoid reverse-engineering a story from a grade.

## Diagnostic Questions

1. Did the Factor Card Health Check run, did it pass, and which metrics does it list as failed?
2. Is the factor's intended applicability consistent with the Health Check coverage basis?
3. Which failure categories does `cs_fail_reasons` return: predictive power, signal stability,
   historical effectiveness, or cross-period stability?
4. Is the return spread monotonic across groups or concentrated in one tail?
5. Do both long and short legs contribute, or does one leg carry the result?
6. Is performance broadly distributed across time or concentrated in a short episode?
7. Does drawdown coincide with market, volatility, liquidity, or coverage changes visible in the
   evidence?
8. Is turnover consistent with the intended economic horizon?
9. Are missingness and cross-sectional size sufficient for the reported statistics?
10. Could the signal be a proxy for size, liquidity, momentum, value, or market exposure?

## Evidence Ladder

- **Observed:** quote exact trusted metrics, chart patterns, and manifest status.
- **Inference:** state the mechanism that could connect those observations.
- **Alternative:** name at least one plausible competing explanation for consequential claims.
- **Experiment:** define the smallest controlled test that distinguishes them.

Use causal language only when the supplied evidence supports causality. Backtest association alone
does not establish a causal mechanism.

## Health And Rating Patterns

### Final F With Strong Sharpe Or Grade Score

A Factor can fail in one category while another metric is strong. Read the available `health_check`,
`cs_success`, and `cs_fail_reasons`; name each returned category, then use the card metrics and
charts to describe that property of the signal and what could improve it. Explain the failure from
this evidence, not from the grade letter.

### High Null Ratio Or Low Health Coverage

Possible causes include source-field availability, warm-up, invalid denominators, pipeline gaps,
or intentional filters and abstention. Inspect inert source and declared applicability. Compare the
target universe with effective cross-sectional breadth over time when that evidence exists. Do not
remove a meaningful filter merely to pass Health; first determine whether the factor definition and
the recorded Health basis express the same research domain.

### Health Passed But Final Grade Failed

The Health Check covers data quality only. Name the categories in `cs_fail_reasons`, then use the
metrics and charts to show how weak each property is: a flat result, a small effect that points the
right way, and a loss call for different experiments.

### Health Missing Or Null

The check was not run or its outcome is unknown. Read `message` or other safe diagnostics when
available, report the evidence gap, and never treat the state as either a Health pass or proof of a
specific runtime error.

### Factor Input Research Contract

When ready inert source references one of the 86 supported fields, use the current global Factor
Plugin Contract only to interpret that exact field. Match `upstream_pipeline_version` when evidence
permits; otherwise label version-specific interpretation as uncertain. Respect the returned unit,
cross-sectional comparability, normalization, missing-value behavior, research caution, and
`runtime_rules.research_guidance`.

Use the reviewed guidance to check same-side amount/quantity scaling, pressure as
`(buy - sell) / (buy + sell)`, aggressive price mean as `price / close - 1`, aggressive price
standard deviation as `std / close`, activity-relative count normalization, calendar-preserving
NaN rolling, 3-day/7-day comparisons for noisy statistics, and exact redundancies. A logarithm
alone does not remove scale exposure. Large trades are not automatically smart money, aggressive
buy/sell fill-price means are not bid/ask quotes or a spread, and native Binance Premium Index
values are already dimensionless and must not be divided by price.

For `binance_intraday`, the D row describes D 00:00-24:00 UTC, aligns to the D daily bar, and
becomes safe only after it actually arrives on D+1. The pre-00:02 UTC publication SLA is not proof
of historical arrival.
Possible missingness causes therefore include both field-specific null conditions and availability
boundaries. Do not shift the D-aligned field again, infer historical availability from the current
task contract, or convert a missing value to zero.

## Controlled Experiment Templates

- **Turnover control:** apply one smoothing or rebalance change; expect lower turnover and define the
  maximum acceptable loss in spread or Sharpe.
- **Tail robustness:** change only the selection breadth; expect the same direction with less tail
  concentration if the mechanism is broad.
- **Coverage test:** tighten only the data-validity threshold; expect stability if missingness is not
  driving the result.
- **Applicability-contract test:** keep the factor formula fixed and propose evaluating Health on a
  predefined applicable universe while also reporting effective cross-sectional breadth. This is a
  research proposal, not an action available to this read-only skill.
- **Source-availability decomposition:** keep the formula fixed and split missingness by field
  availability period and asset coverage; expect gaps to concentrate at explainable data boundaries
  if the source is responsible.
- **Style control:** neutralize or stratify one suspected style; expect residual spread if the factor
  has incremental content.
- **Period stability:** split the covered period into sub-periods with the returned `daily_returns`
  and `group_nav` series; expect the spread to keep its sign in most of them if the mechanism is
  persistent.
- **Horizon test:** keep the version fixed and propose one run at another `fwd_period`, which
  `$factor-mining` makes with `run_factor_version`. It is a new run of the same version, not an
  improvement; compare it with the version's run at its default horizon and name the horizon as
  the only changed condition. If `run_factor_version` is not in the tool list, report this test
  as unavailable instead of proposing an upload.

For each proposal, state the independent variable, expected change, confirmation metric, and
tradeoff. Prefer two or three high-information tests over a long optimization list.

## Decision Language

- **Reject:** evidence contradicts the mechanism or integrity is unreliable.
- **Investigate:** important evidence is missing or alternatives remain unresolved.
- **Revise:** a specific mechanism-level change is justified.
- **Accept:** identity and evidence integrity are trustworthy, direction and group ordering are
  interpretable, performance is not concentrated in one isolated date or group, turnover and
  coverage fit the intended horizon, the major style and liquidity alternatives are named, and the
  Factor does not repeat an existing one at the same-signal cut in
  [Similarity reference values](../../../references/similarity-reference-values.md). The research
  question about this Factor is answered.

Each decision is about the Factor itself: its mechanism, its evidence and what it adds to the
existing Factors.
