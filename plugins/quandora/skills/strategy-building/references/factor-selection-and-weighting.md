# Factor selection and signal weighting

Load this reference when the user delegates Factor choice or asks for a multi-Factor Strategy
design. When the user supplies exact Factors and settings, validate and execute that intent
without redoing the candidate study.

## 1. Fix the goal and candidate scope

Write the goal as a testable question, such as adding an independent return source, improving
year-by-year stability, or reducing concentration in style, liquidity or turnover.

- User-specified entries: evaluate only those; never substitute silently.
- Delegated selection: build a bounded candidate set from `list_strategy_library_factors` and
  disclose the scope actually inspected.
- Do not walk every combination, pick the best single backtest score, or claim a global optimum.

A candidate is one `library_number` with the `direction` it is used in.

## 2. Read the library card

| Field | What it says | Composition question |
| --- | --- | --- |
| `grade`, `composite_sharpe` | How the entry did on its own | Is it strong enough to be the core, or does it fill a gap? |
| `style_exposure` | Exposure of `long`, `short`, and `long_short` (`long - short`) across eight styles: size, liquidity, volatility, momentum, reversal, volume momentum, funding, and BTC beta | Which tilt does each leg bring, and which chosen entry already brings it? |
| `turnover_bucket` | Turnover band, 0 lowest to 10 highest | Can one `rebalance_bars` carry all chosen entries at a reasonable cost? |
| `official` | `true` on an entry that Quandora supplies to every user; the other entries come from the user's own Factors | Which members are the user's own research, and which can also be in other users' Strategies? |

Read `long` and `short` legs individually alongside `long_short`:

- `short` preserves its raw sign: a positive `short` value means the short basket scores above the
  market average on that style.
- A near-zero `long_short` spread does not mean style neutrality when both legs tilt the same way
  (for example, both long and short baskets concentrating in high-liquidity coins).
- A large negative `long_short` exposure on `size` or `liquidity` can come from shorting mega-caps
  (`short` strongly positive) rather than longing small-caps (`long` strongly negative), which
  carries very different crowding and risk behavior.

Missing or `null` values stay unknown, never zero. The card names no mechanism, inputs or horizon;
a mechanism read from style exposure is an Inference. Card statistics describe the entry alone and a
Strategy backtest has its own costs, breadth, funding, and rebalance, so card `composite_sharpe` and
Strategy `sharpe` are not the same measure and need not agree. Grade `F` or low `composite_sharpe`
entries appear in the library and are selectable, but adding a weak entry purely to offset a tilt
often degrades net performance unless a control run proves positive marginal value.

## 3. Compare entries

`rank_similar_library_factors` takes one `library_number` and returns up to ten of the other entries
at each end, in order: `most_similar`, closest first, and `least_similar`, furthest first. Ask it for
the core entry, and for each entry you then add. The question decides `order_by`:

| `order_by` | Compares | Use it to ask |
| --- | --- | --- |
| `long_short` (default) | Long-short returns on the side each card describes | Do the two earn and lose on the same days? |
| `value_abs` | Factor values, in either direction | Do they rank the coins the same way? |
| `ic_abs` | Rank IC over time, in either direction | Do they predict well at the same times? |

- The order is the whole result. It says which entry is closest among the ones in this library; the
  closest one can still be quite different when the library is small or varied.
- An entry in neither list lies between the two ends or has no stored comparison. Both lists are
  empty when nothing can be compared yet.
- `long_short` assumes the default `positive` direction. Using one of the two entries in `reverse`
  turns the relation around: its most similar entries become the ones that offset it.
- The lists narrow the candidates; the cards and a control run decide. An entry high in
  `least_similar` still needs a return of its own.

Then compare **all eight style dimensions** across the chosen entries — both `long_short` and the
individual `long` and `short` legs, with sign. Do not stop at `size` and `liquidity` alone:

- Entries that match closely across all eight dimensions (and both legs) hold largely overlapping
  baskets and concentrate the Strategy.
- Watch for extreme single-style tilts (large magnitudes on dimensions such as `momentum`,
  `size`, `liquidity`, or `volatility`), which tie performance heavily to one style regime.
- Two entries with very similar `size` and `liquidity` exposures can still differ meaningfully on
  secondary dimensions such as `volatility`, `momentum`, `funding`, or `beta_btc`, where one entry
  offsets the core entry's tilt.
- A place in the lists and a style difference are both reasons to try a combination; a leave-one-out
  control run is the evidence for it.
- Card `style_exposure` describes the entry in its default `positive` direction. Setting
  `direction: "reverse"` swaps the entry's long and short sides (negating its `long_short` style
  tilt) and bets against its standalone card signal; use `reverse` only with an explicit thesis
  (such as testing a residual spread between two closely tilted entries) and verify with a control
  run that it improves rather than drags down the Strategy.

## 4. Build the composition

Build as core entry → core gap → supplementary entry. Start from the entry that best serves the goal
and name its weak side: a dominant tilt, high turnover, or the period where its Strategy lost. Each
added entry must bring a different tilt or a lower cost; stop when additions bring only repeated
exposure and cost.

Decision rules:

- Among entries that are nearly identical across all eight style dimensions (and both legs) and near
  the top of each other's `most_similar`, keep the one with the better card; do not keep duplicates
  just to raise the count.
- When two candidates share primary tilts (such as `size` and `liquidity`) but differ on secondary
  dimensions (such as `volatility`, `momentum`, or `beta_btc`), a higher card `grade` or
  `composite_sharpe` does not guarantee higher marginal value in the combined Strategy; keep the
  entry whose leave-one-out control run actually improves the Strategy.
- An opposite tilt helps only when the entry also has a return of its own. A weak entry added only as
  a hedge can lower the result; keep it only when a control run shows it helps.
- Match `rebalance_bars` to the selected entries' `turnover_bucket`s (0 lowest to 10 highest):
  lower-bucket, slower-moving entries generally fit multi-day rebalancing because unnecessary daily
  rebalancing inflates turnover and fee drag, whereas higher-bucket, faster-moving entries can decay
  if rebalanced too slowly. Note the cadence tradeoff whenever slow and fast entries are mixed under
  one `rebalance_bars`.
- `reverse` is for an entry whose opposite sign is the thesis; state the reason and test it with a
  control.
- Do not collapse the card into an undefined total score. Keep the reason for each selection and
  exclusion so that the choice stays auditable.

Freeze the specification from the goal and the cards: `ranking` for breadth, `strategy_type` for the
direction, `rebalance_bars` for turnover and cost. Set other specification fields only when the live
schema supports them, never by enumerating settings and picking the best backtest curve.

## 5. Freeze weights and specification

Factor weights are signal weights, not asset weights or Portfolio capital weights.

- The AI's final recommendation always uses equal weights: omit `weighting` and the server
  derives them.
- Record or execute non-equal weights only when the user explicitly supplies them. Label them
  user-specified, never an AI recommendation, and show the equal-weight version of the same
  Factors beside them.
- User `weighting.weights` are finite positive numbers that sum exactly to 1, one per entry of the
  ordered `library_factors`.

Equal weights do not mean equal risk contribution. If equal weights concentrate mechanism, style,
liquidity or implementation risk too much, remove or replace the entry without marginal value
and weight the rest equally. If that is still unacceptable, conclude that the candidate set does
not make a Strategy. Never optimize weights to hide concentration or redundant Factors.

Never enumerate parameters or compositions and keep the best in-sample curve.

## 6. Output and handoff

A design states the goal, candidate scope, library cards, the similarity and style comparison, the
core gap, selection and exclusion reasons, ordered entries, the equal-weight recommendation, the Strategy specification, evidence
gaps and a validation plan. A design-only request stops here.

The validation plan preregisters, in the decision's `research_note`, one complete equal-weight
composition and a small number of controls with explicit hypotheses, such as the composition
without one suspected redundant entry. A request for one exact Strategy covers
only that definition and its Run; preregistered controls run when the user's goal includes
validating the composition, as in the Strategy call order. Never iterate over
compositions, weights or settings and keep the best in-sample result.

Once execution is authorized, freeze identities, order, weights and settings and continue with the
[Canonical Strategy Workflow](ordinary-strategy-workflow.md). After the backtest, hand the exact
`strategy_run_id` to `$strategy-analysis`; never assemble an authoritative Strategy result from
single-Factor metrics.
