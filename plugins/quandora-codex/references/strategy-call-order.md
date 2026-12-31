# Strategy call order

Use this order to build a multi-factor Strategy. Bare lists, explicit analysis-only requests and
exact supplied definitions retain their scope.
Follow [Research notebook](research-notebook.md) for notes, conclusions and typed `references`.

## Build a multi-factor Strategy from the strategy library

1. Call `get_research_context` with `stage: "strategy"`.
2. Call `list_strategy_library_factors`, with `sort: "composite_sharpe"` when the goal names no other
   order. Read enough pages for a bounded candidate set and state the scope inspected.
3. Choose a core entry, then add an entry only for a gap it fills, using
   [Factor selection and signal weighting](../skills/strategy-building/references/factor-selection-and-weighting.md).
   Call `rank_similar_library_factors` for the core entry and for each entry added: `most_similar`
   shows likely repeats, `least_similar` candidates that behave differently. Compare
   `style_exposure` across all eight dimensions — both `long_short` and individual `long` and
   `short` legs — plus `turnover_bucket` across the chosen cards, name the tilts they share, and
   match `rebalance_bars` to the entries' turnover bands.
4. Call `create_strategy_family`, or `create_strategy` for an existing Family, through
   `$strategy-building` with equal Factor weights (omit `weighting`). The note names the chosen
   entries by `library_number`, the reason for each, the shared tilts and the controls preregistered
   for step 6; its `references` list the Strategy runs or versions relied on, if any.
5. Call `submit_strategy_backtest`, then `wait_for_runs`; read `get_strategy_backtest` and analyze
   through `$strategy-analysis`. Call `record_research_conclusion` with the Strategy run in
   `references`.
6. Run the controls preregistered in step 4, normally one per member, each removing that member
   with the remaining Factors equally weighted. Use `create_strategy` with `relation: "control"`,
   then `submit_strategy_backtest` and `wait_for_runs`. Keep other rules and the window fixed.
   Leave-one-out controls directly measure each member's marginal value and can overturn standalone
   card rankings: a higher-grade entry can still hurt the Strategy if its tilts are redundant, while
   a lower-grade entry with offsetting secondary tilts can improve Sharpe and drawdown. A control
   chosen after seeing results is a new experiment with its own hypothesis, not part of this
   validation. Read and compare results through `$strategy-analysis`; each note/conclusion
   references the baseline and compared runs.
