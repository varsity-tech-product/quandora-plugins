---
name: strategy-building
description: Builds one non-optimizer Quandora Strategy from the strategy Factor library, recommending only equal Factor weights, and lists the factors available for a Strategy. Use when the user asks to design, create, revise, backtest, rerun, retrieve, or export that Strategy. Do not use for multi-Strategy Portfolio composition, Paper execution, or deep diagnosis.
---

# Quandora Strategy Building

Follow [Connection and Security](../../references/connection-and-security.md) for automatic
recovery, exact-name tool lookup and the once-per-session release check; preserve existing update authority. After a
failed mutating call, follow [Failed mutations](../../references/failed-mutations.md).
Follow [Research intent and evidence](../../references/research-workflows.md) for backtest/forward
scope, capability-aware conclusions and authorization-preserving handoffs.
Follow [Research notebook](../../references/research-notebook.md) to read prior research before
deciding, write the hypothesis with each decision and record a conclusion after each result.

Use the authenticated `quandora` connection for one canonical lifecycle:
StrategyFamily → immutable Strategy → StrategyRun. Creating a definition and submitting its Run
are distinct calls within the same authorized task. There is no alternate ad-hoc submission path.

Route one to five exact Strategies to `$portfolio-building`, simulated execution and observation
to `$portfolio-trading-analysis`, and diagnosis of existing results to `$strategy-analysis`.

For archive waits, stale `sync_failed`, inline `too_large`, or bundle channel limits,
follow [Strategy delivery recovery](../../references/strategy-delivery-recovery.md).
For named objects, follow [Name discovery](../../references/object-discovery.md) to resolve exact identities.

Use [Strategy call order](../../references/strategy-call-order.md) for a multi-factor Strategy.

A Strategy turns entries of the strategy Factor library into one traceable definition: library
card → ordered `library_factors` → immutable Strategy → StrategyRun. The cards say why entries
belong together; the Strategy backtest and its controls say what each entry adds.

## Tools

- Factor selection: `list_strategy_library_factors`, `rank_similar_library_factors`,
  `get_strategy_capabilities`.
- Families: `create_strategy_family`, `list_strategy_families`, `get_strategy_family`.
- Immutable definitions: `create_strategy`, `list_strategies`, `get_strategy`.
- Runs: `submit_strategy_backtest`, `list_strategy_backtests`, `get_strategy_backtest`.
- Research notebook: `get_research_context`, `list_research_notes`, `record_research_conclusion`,
  and `wait_for_runs` for waiting.
- Export: `download_result_bundle` with `kind: "strategy"` and the canonical StrategyRun ID.

These are canonical actions on the configured MCP dependency. Let the host resolve its qualified
names. Missing tools do not authorize aliases or direct internal HTTP. Use `get_quandora_guidance`
only when the current schema leaves a relevant workflow detail unclear; it is not an entry gate.

## Route and Execute

For a bare factor-list request, call only `list_strategy_library_factors` with one bounded page.
Use `grades`, `library_numbers` and `sort` for supported constraints and preserve the opaque page
token byte-for-byte. Do not start research or auto-page from an inventory request. The library has
its own numbers and update schedule, so the current list is the answer to which factors a Strategy
can use, also when the user asks about one particular Factor.

For a design request or delegated Factor choice, follow
[Factor selection and signal weighting](references/factor-selection-and-weighting.md); a
design-only request stops at the proposal without creating a definition or submitting a Run.
Ask `rank_similar_library_factors` which entries are close to the core entry, judge shared tilts
across all eight styles (both `long_short` and individual `long` and `short` legs), align
`rebalance_bars` to the entries' `turnover_bucket`s, and measure each entry's marginal value with a
leave-one-out control run.

For a Strategy request, follow [Canonical Strategy Workflow](references/ordinary-strategy-workflow.md).
Read `get_research_context` with `stage: "strategy"` first. Choose library entries, prepare
one named immutable definition, create its Family if needed, then submit a Run with a fresh
`client_request_id` when requested. Optional `start_date` and `end_date` select ordinary research
periods; omissions use server-owned standard defaults. Keep dates out of Strategy definitions and
preserve accepted retry identity as described in
the Canonical Strategy Workflow. A brand-new idea starts a new Family: `create_strategy_family`
with a `research_note` whose `relation` is `new_direction`. A revision of an existing idea calls
`create_strategy` in its Family with the exact base and `relation` `improvement`, or `control` when
it removes or changes one Factor or rule to measure its contribution; create each control with its
own call and hypothesis. Always include `references` to the exact Strategy runs and versions used
for the decision, or an empty list when it rests on library cards alone, and name the entries by
`library_number` in the note text. Write the note in the user's language and begin `hypothesis` with a
one-sentence topic of at most 60 characters. The backtest submission of a new definition carries no
second note. A request to build and backtest covers both calls; do not add a confirmation at each
step or Skill handoff. Choose missing settings from the research context and returned candidates;
record why in `research_note.hypothesis` for a new direction or `change_summary` otherwise.
`direction` is `positive` by default and uses the entry as its card describes it; `reverse` uses the
opposite sign and needs a stated reason.

A goal can cover both Factor mining and Strategy building, also in repeated rounds. Each round then
holds two complete jobs. `$factor-mining` submits a Factor, reads its result, records its conclusion
and takes its next change from that Factor's own result. Strategy building reads the current library
list, chooses entries by their cards and takes its next change of members or settings from the
Strategy's own result. A round continues with the list as it is. When the request is to build from the
Factor once it is in the library, say that the library has its own numbers and update schedule, then
build this round's Strategy from the entries the list holds now and go on to the next round.

The Factor Plugin Contract owns raw input definitions, including `binance_intraday` semantics and
D/D+1 availability. Strategy construction consumes library entries by number; it must not
copy the 86-field semantic registry or reviewed research policy, select raw data columns,
re-normalize a Factor's inputs, or apply an
additional date shift. Route a request to author or change an input-level thesis to
`$factor-mining`.

For a changed definition or another Run of an existing Strategy, follow
[Immutable Definition Changes](references/canonical-strategy-workflow.md).

## Factor Weights

Every Strategy you design or recommend uses equal Factor weights: omit `weighting` and the server
derives them. Use non-equal weights only when the user supplies them; label that definition
user-specified, never an AI recommendation, and show the equal-weight version of the same Factors
beside it. User weights are finite and positive, sum exactly to 1 and align with the ordered
`library_factors`. Never search for, recommend or pick in-sample best weights. If equal weights
leave an unacceptable concentration, change the Factor set or report that the candidates do not
make a Strategy; do not reweight to hide it. Factor signal weights, Strategy asset weights and
Portfolio capital weights are different quantities.

## Observe and Deliver

Copy `run.strategy_run_id` from submission, wait with `wait_for_runs`, then read it with
`get_strategy_backtest`.
For history, `list_strategy_backtests` requires the exact `strategy_id`. Family and Run lists use
`page_size`/`page_token`; they do not accept `query` or `filters`. Definitions in a Family are read
with `list_strategies(strategy_family_id=...)`. Preserve the returned identities and states.

An ambiguous write is not permission to submit a replacement or change its payload. After a failed
create or submit, follow [Failed mutations](../../references/failed-mutations.md): the Run may
already exist. For a submit, read `list_strategy_backtests` for the original immutable `strategy_id`
and reconcile any exact returned Run with `get_strategy_backtest`; do not use an internal command
ID or treat a merely similar Run as proof. Allow bounded reads for delayed visibility, then report
remaining uncertainty. A repeat with the same `client_request_id` and identical parameters recovers
the same operation, also after ten minutes; never replace an uncertain submission with a fresh ID.
A definitive `factor_needs_optimization` rejection identifies the affected Factors in
`error.details.factor_family_ids`. Report those returned Families and the reason. Do not retry the same
rejected input, silently remove or substitute Factors, or infer that the rejection created a Run.
Continue Factor repair only within the user's authorized scope.
A `library_factor_not_found` rejection lists the numbers that cannot be used in
`error.details.library_numbers`: read the current list and choose again. `strategy_library_required`
means the call named members another way; send `library_factors`.
A failed Run remains historical evidence. A requested rerun calls `submit_strategy_backtest`
for the same immutable Strategy with a fresh `client_request_id`; a changed definition must first
create a new Strategy. Generate the ID before submitting, preserve it across retries, and never
reuse it with different parameters or a different Strategy.

After a terminal Run and a readable archive, use
[Strategy Result Bundle Delivery](references/result-bundle-delivery.md) for requested export.
The default completed local path is `Quandora result/strategy/<strategy_slug>.zip`.
Analysis uses server artifacts through `$strategy-analysis`; a local ZIP is not a prerequisite.

For Trading preparation, hand the exact Strategy to `$portfolio-building` for a one-component
Portfolio. A backtest does not start Monitoring: PB runs it only for a shared Portfolio, and a private
forward test is an explicit Simulation request for `$portfolio-trading-analysis`. Do not start a
TradingRun here.

## Final Response

State the Strategy name, Family/definition/Run identities when useful, observed Run/archive state,
safe diagnostics, and verified export path when saved. After a terminal Run, record a one- or
two-sentence conclusion on that `strategy_run` before answering; the server files it under the
Strategy version with `run_id`. Preserve missing evidence as unavailable. Use the user's language
while preserving tool names, schema fields, and returned identifiers.


## Library Favorites

For Factor/Strategy stars and folder-independent metadata, follow
[Library Favorites](../../references/library-favorites.md).
