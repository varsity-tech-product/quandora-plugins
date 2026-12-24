# Factor call orders

Use the matching order for a new Factor direction, an improvement of an existing Factor or filing the
Factor library. Bare lists, explicit analysis-only requests and exact supplied definitions retain
their scope. Read tool schemas for `nearest_factors` and `similar_thread`; absent or `pending` means
not yet measured, and `incomplete` is partial coverage, not proof of novelty. A Factor card's
`nearest_factors` is its version's novelty at first submission, the same snapshot for every run of
that version.
Follow [Research notebook](research-notebook.md) for notes, conclusions and typed `references`, and
[Similarity reference values](similarity-reference-values.md) for the same-signal cut, the grouping
cut and which statistics are usable.

## Consecutive-repeat stop rule

A submission's nearest correlation is the larger of its nearest owned and its nearest official
absolute value correlation.
Within one task, after three consecutive Factor submissions whose nearest correlation meets the
same-signal cut, stop that direction. When an official Factor meets the cut, tell the user that
the official library already offers this signal and name that official Factor. Change direction or
end the Factor search and report the three runs and their nearest evidence. Missing or incomplete
evidence cannot reset the count or establish novelty; resolve it or report the unresolved
comparison and stop the bounded search.

## New Factor direction

1. Call `get_research_context` with `stage: "factor"`. Treat threads whose `similar_thread.value_abs`
   meets the same-signal cut as one idea. Skip ideas already rejected by their conclusions unless
   the proposed change addresses the recorded reason.
2. Choose an uncovered idea; read its scoped contract through `$factor-mining`, then call
   `submit_factor_research` with `relation: "new_direction"`. In `research_note.references`, name
   the exact versions and runs read from those threads, not a thread ID typed as a version.
3. Call `wait_for_runs`, then `get_factor_backtest_window_cards` for the exact terminal run.
   Call `list_research_notes` with `subject: {type: "factor_version", id: <submitted factor_id>}`;
   it returns every note on that version. Select the hypothesis card, and read its `run_id` and
   `shown_run` to see which run it is about and which run's results it shows.
4. Read that card's `nearest_factors`, using absolute `value_mean` for its ranked rows.
   When the card or snapshot is absent, `pending` or `incomplete`, call
   `rank_similar_factors` with `order_by: "value_abs"` and page with the same selectors and returned
   token until `complete`; retain coverage. If it remains unavailable, report that gap.
   Then call `rank_similar_official_factors` for the same run with `order_by: "value_abs"` and
   page with the same candidate and returned token until `complete`; retain its coverage too.
5. Call `record_research_conclusion` with the nearest Factor and its absolute value correlation,
   or the measured empty-neighbor result or evidence gap, and the nearest official Factor
   (`official_factor_id`, name and absolute value correlation) or its gap. Its `references`
   include the analyzed run and exact neighbor runs/versions used; never invent a neighbor for
   an empty result.
6. Improve a novel, promising Factor or change direction, applying the consecutive-repeat stop
   rule above. Carry the comparison evidence into the next decision's `references`.

## Improve an existing Factor

1. Call `get_research_context` with `stage: "factor"`; select the thread's `best_version_id` as
   parent. Read `get_factor_family_history` to resolve its exact completed run at its default
   horizon and read its card with `get_factor_backtest_window_cards`.
2. Through `$factor-mining`, call `submit_factor_research` with `relation: "improvement"`, the
   exact parent and `references` to the parent run/version and motivating evidence. Change the
   object and keep the parent's horizon. State the expected metric change before submitting. To
   test only another horizon, rerun the parent with `run_factor_version` instead; it is not an
   improvement. If `run_factor_version` is not in the tool list, report the horizon test as
   unavailable.
3. Call `wait_for_runs` and read the new card with `get_factor_backtest_window_cards`, then call
   `compare_factor_runs` against the parent run only to obtain the monthly breakdown. Compare
   headline metrics only when both runs use the same horizon; otherwise state the difference
   instead of ranking them. Also apply the new-direction order's notebook-card,
   nearest-neighbor and official-Factor reads so the task's repeat count uses the nearest.
4. Call `record_research_conclusion` with both runs in `references`. If value correlation meets
   the same-signal cut and headline metrics barely moved against the stated expected effect,
   say the change did not alter the signal. Apply the repeat stop rule before another submission.

## File the Factor library

1. At a Factor round's end, or after finding unfiled owned Factors through
   `list_library_folder_items`, call `cluster_owned_factors` with `metric: "value_abs"` and the
   grouping cut. Use the measured groups and state incomplete coverage.
2. Follow [Factor similarity](../skills/factor-analysis/references/factor-similarity.md): read all
   `list_library_corrections` pages first, then `list_library_folder_items` and
   `list_library_folders` for a fresh revision. Preserve corrected and user-managed placements.
3. Call `replace_factor_library_classification` with `expected_revision` and the complete agent
   placement list; use its placement notes for the grouping reasons. Read folders and items back.
   In the Factor round's `record_research_conclusion`, include the grouping decision and exact
   compared Factor runs in `references`; filing itself has no `research_note` input.
