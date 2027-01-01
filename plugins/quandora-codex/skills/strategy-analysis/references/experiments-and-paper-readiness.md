# Controlled Experiments And Paper Readiness

Optimization proposals are research hypotheses, not automatic actions.

## Experiment Design

For each proposed test, state:

1. the single changed variable or tightly bounded change set;
2. the observed evidence motivating it;
3. the mechanism and at least one alternative explanation;
4. the expected direction of change;
5. the metric or chart that confirms or rejects the hypothesis;
6. the principal tradeoff.

Useful controlled tests include:

- leave-one-out control: remove one member and keep the remaining members equally weighted to
  measure its true marginal value (a higher-grade card can still hurt a combination if its tilts are
  redundant);
- replace one redundant or high-cost member with a candidate that brings distinct style exposure
  (equally weighted);
- flip or remove a `reverse` member to separate style-offset benefit from standalone return drag;
- change ranking breadth while keeping composition and fees fixed;
- change rebalance cadence (`rebalance_bars`) to match members' `turnover_bucket`s while measuring
  turnover, fees, and decay;
- rerun with one suspected style control;
- inspect cost and funding exposure without proposing changes to server-owned fees.

Never propose non-equal Factor weights. When the user supplied custom weights, compare that Run
against the equal-weight baseline of the same members.

The public evidence described by this Skill does not guarantee per-factor correlations or automatic
ablations. Propose them as future controlled runs rather than reporting nonexistent results.

## Paper Readiness Questions

- Is server evidence integrity trustworthy and is the exact run configuration known?
- Is performance distributed across time rather than concentrated in one short episode?
- Is drawdown depth and recovery acceptable for the intended risk budget?
- Are turnover and modeled costs plausible?
- Is nominal neutrality supported by realized exposure evidence?
- Are major style, size, liquidity, and market alternatives understood or queued for testing?
- Are important artifacts missing or null?
- Does the evidence include a distinct validation scope, or only IS/ALL evidence that includes IS?
- When retained `factor_references` lineage exposes input fields, does it use one of the 12
  first-seven-day bucket fields excluded from default Paper-ready recommendations?
  (`trade_vol_max_b` and `trade_vol_max_s` are not in that set.)
- Would required history be complete for every selected Factor? Paper fails required-history
  readiness before Lean instead of silently dropping incomplete symbols.

## Decisions

- **Reject:** integrity or results contradict the intended mechanism.
- **Research:** important alternatives or evidence gaps remain.
- **Controlled rerun:** one or more falsifiable changes should be tested through `$strategy-building`.
- **Consider Paper:** evidence is sufficient for user review, but Portfolio preparation can proceed within an existing authorized task; PB starts automatic
  Monitoring only for a shared Portfolio, so propose an explicit Simulation for a person to decide.

Never start, stop, or monitor Paper Trading from this skill. Never present Paper readiness as a
guarantee of live performance.
