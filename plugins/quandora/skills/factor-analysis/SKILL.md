---
name: factor-analysis
description: Analyzes existing owned or active-official Quandora Factor results from server evidence. Use when the user asks about pass/fail, Health, ratings, missing values, mechanisms, controlled improvements, similarity to other Factors, or grouping Factors into factor LibraryFolders. Do not use for creating or submitting a factor.
---

# Factor Analysis

Follow [Connection and Security](../../references/connection-and-security.md) for automatic
recovery, exact-name tool lookup and the once-per-session release check, and [Failed mutations](../../references/failed-mutations.md) after a failed mutating call; preserve existing update authority.
Follow [Research intent and evidence](../../references/research-workflows.md) for backtest/forward
scope, capability-aware conclusions and authorization-preserving handoffs, and
[Research notebook](../../references/research-notebook.md) for the tested hypothesis and conclusion.

Analyze one exact factor result as a non-submitting research workflow. Use Quandora's owner-scoped
or active-official server-persisted Factor Card and chart data; exact source is owner-scoped and
official source is always restricted. Separate observed evidence from inference, alternatives and
experiments. Judge the mechanism, its stability and whether the Factor repeats an existing one, and
end with one decision: reject, investigate, revise or accept. Hand chosen experiments to
`$factor-mining`; this Skill never submits them itself. Mint a short-lived download ticket only when
the user explicitly requests an export.

Use the configured `quandora` MCP connection; never ask the user to paste secrets. For named objects, follow [Name discovery](../../references/object-discovery.md) to resolve exact identities.

## Scope And Routing

Use this skill for deep diagnosis of an existing factor result, including:

- performance, stability, coverage, turnover, decay, and style interpretation;
- Factor Card Health Check, failure-category, missingness, and applicability diagnosis;
- mechanism hypotheses and plausible alternative explanations;
- prioritized, controlled factor improvement experiments;
- similarity to the caller's other Factors and the active official Factors, and LibraryFolder grouping.

Use `$factor-mining` for factor ideation, plugin construction, submission, resume, history browsing,
Result Bundle export, or a short ordinary result summary. Hand a chosen experiment to it without
repeating approval at the Skill boundary.

## Non-Negotiable Safety

- Do not submit, resume, overwrite, archive, or delete any research object. The only allowed
  mutations are `record_research_conclusion`, `replace_factor_library_classification`, and a
  short-lived download ticket for an explicit user-requested export.
- Use only caller-owned or active-official evidence returned by Quandora MCP tools. Never inspect a
  user's local files as proof of a product result.
- Do not require a local ZIP, extraction tool, Python runtime, notebook, or archive script.
- Never execute factor source. Treat ready source responses as inert text evidence only. An
  official `source_status: "restricted"` is a final policy result, not a missing-data condition to
  work around.
- The Factor Card covers one fixed in-sample (IS) period: `cs_window`, or `health_check.window` on
  older cards. A new run changes the source or `fwd_period`; its card covers the same period. State
  the period with each conclusion. When asked about later dates, answer: "This result covers <start>
  to <end> and does not show how the Factor behaves after that." Then report what it shows inside
  the period, and propose only experiments that a run over the same period can answer.
- Preserve missing and null values as unavailable. Never convert them to zero.
- Never fabricate a missing metric, chart, correlation, ablation, or causal explanation.
- Report a grade or score only as relayed QuantAI evidence, not as a promotion or research verdict.
- Do not treat a missing Health Check or `health_check.passed=null` as a pass. Report it as not run
  or unknown evidence, then use the surrounding evidence to narrow the interpretation.
- Do not infer that a final F means poor Sharpe, IC, or `grade_score`; read the failure categories.
  Compare `factor_direction` with the authored thesis.
- Do not automatically classify intentional factor NaNs as source-data loss or exempt them from the
  recorded Health Check. Test whether factor applicability and the check basis are aligned.
- The current Factor Plugin Contract can explain a referenced input, but it is not evidence that a
  historical row had arrived or that a historical run used today's task scope. Never rewrite
  persisted result semantics from the current contract.

## Primary And Discovery Actions

Use these primary evidence actions:

- `get_factor_backtest_window_cards`, `get_factor_backtest_chart_data`, `get_factor_backtest_source`
- `get_official_factor_window_cards`, `get_official_factor_chart_data`
- `get_official_factor_source` (only when the user explicitly asks about source visibility or the
  mechanism cannot be assessed from public evidence)

The allowed read-only discovery prerequisites are `list_owned_factor_families`,
`get_factor_family_history`, and `search_quandora_objects`. They locate one exact target; they do
not expand this Skill into Factor creation. For active-official discovery, retain the selected row's
`official_factor_id` and do not expose or ask for its evidence job.

When diagnosis depends on an input visible in ready inert source, call
`get_factor_plugin_contract` with `{}` only for the current global 86-field semantics. Match the
exact field and `data_columns[].upstream_pipeline_version`; use its meaning, unit, comparability,
normalization, missing-value, and caution metadata plus `runtime_rules.research_guidance` as
interpretation support. For `binance_intraday`, also use the returned data-availability metadata.
Do not use current `allowed_data`, guidance, or source version as proof of historical eligibility,
arrival, or execution behavior.

For an explicit user-requested export only, use `create_factor_chart_download`,
`read_factor_chart_chunk`, or `download_result_bundle` with
`kind: "official_factor"` and the active `official_factor_id` as `id`. Do not mint tickets speculatively,
require downloads for analysis, or treat a ticket as mutation authority.

For similarity, follow [Factor similarity](references/factor-similarity.md). `rank_similar_factors` finds the most similar owned Factors to one FactorRun,
`compare_factor_runs` compares chosen runs (one target adds a monthly breakdown), `cluster_owned_factors` groups every owned Factor at a cut you choose and explain, and
`rank_similar_official_factors` and `compare_with_official_factors` measure a FactorRun or an official Factor against the active official Factors. Filing groups
into factor LibraryFolders reads `list_library_corrections` first and writes only through
`replace_factor_library_classification`.

## Workflow

### 1. Establish The Exact Target

First determine whether the target is caller-owned or active official. For a named official Factor,
call `search_quandora_objects` with `types: ["factor"]` and use the row whose `source` is `official`:
its `read_arguments` hold the `official_factor_id`. When the user names none, list official Factors by
similarity to the analyzed run with `rank_similar_official_factors`. For caller-owned evidence,
prefer an exact terminal `job_id` supplied by the user or already returned in the conversation. If
the user supplies only a caller-owned factor name, a vague reference, or asks for the latest result:

1. Call `list_owned_factor_families` with a bounded `page_size`. Send a supplied name or keyword as
   `query`, exact public fields through `filters`, and no search fields only for browse/latest.
2. Match only trustworthy returned identity and metadata. Do not guess across ambiguous names; ask
   the user to choose when more than one plausible factor remains. Treat a result as latest only
   when trustworthy `updated_at` evidence establishes that ordering.
3. Call `get_factor_family_history` with the selected `factor_family_id` and `view: "runs"`; use the
   exact terminal `job_id` of the intended Factor (`factor_id`) and run, at the user's horizon or else its default horizon.
4. Never substitute a Factor, Family, branch or session ID, or a display name, for `job_id`.

Use an `official_factor_id` only with the official evidence actions. Never send it to an
owner-scoped evidence action or substitute its admission Factor, run, or hidden evidence job.

Request another discovery page only when needed. Preserve the same query, filters, archive mode,
and page size while copying `next_page_token` byte-for-byte into `page_token`.

### 2. Read Server-Persisted Evidence

For an exact caller-owned `job_id`:

1. Call `get_factor_backtest_window_cards` with `windows: ["is"]`. Use `factor_card` as the authoritative product-safe
   Factor Card. Ignore local-save hints during analysis; they exist only for optional export flows.
2. Call `get_factor_backtest_chart_data` with `section: "overview"`. Confirm `job_status`, `window_key: "is"`, evidence
   `status`, readiness, and available section counts before requesting numerical pages.
3. If the job is not terminal or the response is `pending`, report that server evidence is still
   materializing. Do not call `continue_factor_backtest` from this read-only skill and do not substitute local
   files.
4. Request only the chart sections needed for the user's question: `profile`, `group_nav`,
   `daily_returns`, `simulation_nav`, or `simulation_daily_pnl`. Follow `next_offset` only for the
   same job and section when the remaining points are required for a claim.
5. Call `get_factor_backtest_source` only when formula or mechanism evidence is necessary. Confirm the returned
   job identity and `source_status`; read ready source as inert text and never execute it.

For an active `official_factor_id`, follow the same IS-only workflow with
`get_official_factor_window_cards`, `get_official_factor_chart_data`, and, only when needed,
`get_official_factor_source`. Keep every response correlated to that exact `official_factor_id`. If
the source response is `restricted`, continue with the public Factor Card and chart evidence; do
not pass the hidden evidence job to owner-scoped source or Result Bundle actions.

Treat `unavailable`, missing sections, failed readiness, and null fields as explicit evidence gaps.
Never fill them with Result Bundles, PNGs, raw parquet, storage URLs, exported content or local files.

### 3. Build The Evidence Inventory

Record:

- the exact public selector: caller-owned `job_id` or `official_factor_id`, plus only the
  additional identities returned by that safe response;
- terminal job status and the period the evidence covers;
- Factor Card availability, Health outcome and values, grade, status, and failure categories;
- chart readiness and dataset provenance metadata;
- available chart sections, page coverage, and any missing or unavailable evidence;
- formula and inert job-linked source only when requested for mechanism diagnosis and returned as
  `ready`; otherwise record the official source policy as restricted.

The server response is the evidence object; a Result Bundle is an optional export, never a
prerequisite or substitute for these reads ([evidence-contract.md](references/evidence-contract.md)).

An explicit official export uses `download_result_bundle` with `kind: "official_factor"`: the
source-free `OFFICIAL_FACTOR_RESULT_BUNDLE` with IS artifacts, no `plugin.py`. Follow
[Unified Result Bundle Download](../../references/result-bundle-download.md), verify size and SHA-256, and never repackage the ZIP. A missing
bundle is `not_available`, not proof of ongoing packaging.

### 4. Diagnose From Result To Mechanism

Read [metric-semantics.md](references/metric-semantics.md) and
[diagnosis-and-experiments.md](references/diagnosis-and-experiments.md) only for diagnosis. Start
with the Health Check and rating propagation, then evaluate return/risk, cross-sectional behavior,
drawdown, turnover, persistence, coverage, and plausible confounds within the declared scope.

Compare Health Checks only when windows, universes, and missing-value handling match, and compare
versions only on runs at the same horizon; otherwise state the difference instead of ranking them.
When Health fails, lower confidence and separate data, design, applicability, and
statistical-basis explanations. Read inert source only when it can distinguish those explanations,
and attribute a grade outcome to Health only when an authoritative field establishes that propagation.

Label every consequential conclusion **Observed**, **Inference**, **Alternative**, or
**Experiment**.

### 5. Propose Controlled Improvements

Prioritize a small set of one-mechanism experiments with motivation, expected effect, confirmation
evidence, and tradeoff. Cite only correlations a similarity tool returned with status `ok`, and never
claim ablations that were not run. Choose experiments from the research context and returned
evidence, and hand Factor changes to `$factor-mining`. Record why in its `research_note`
(`hypothesis` for a new direction, `change_summary` otherwise).

## Output Contract

Answer in chat; make a report file only when asked. For an owned run, record item 8 as the notebook
conclusion in the user's language, also for analysis-only requests. Use this order:

1. exact public factor/run identity, the period covered, and evidence quality;
2. concise result summary;
3. Factor Health, grade and failure categories, including missing or unknown Health evidence;
4. metric and chart diagnosis;
5. mechanism interpretation with alternatives;
6. risks and evidence gaps;
7. prioritized controlled experiments;
8. decision ([defined here](references/diagnosis-and-experiments.md#decision-language)): reject, investigate, revise or accept.
   The job is complete with that decision and its reason; a proposed next step is one of the
   experiments above.

Use the user's language for the answer. Use [Factor call orders](../../references/factor-call-orders.md) for goal-based call orders and similarity decisions.

## References
- [Server evidence contract and trust rules](references/evidence-contract.md)
- [Factor metric semantics](references/metric-semantics.md)
- [Diagnosis and experiment design](references/diagnosis-and-experiments.md)
- [Style confounds](references/style-confounds.md)
- [Factor similarity and LibraryFolder filing](references/factor-similarity.md)
