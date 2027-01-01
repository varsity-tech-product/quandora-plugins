# Immutable Definition Changes

The only hierarchy is StrategyFamily → immutable Strategy → StrategyRun. Use each returned
`strategy_family_id`, `strategy_id`, and `strategy_run_id` only for its matching resource.

Read an existing definition with `get_strategy(strategy_id=...)`. Its persisted `specification`
and ordered members establish the base: `library_factors` with `library_number` and `direction`, or
`factor_references` in an earlier definition. Do not reconstruct them from names, a latest
Run, or missing metadata. An incomplete historical definition stays readable; do not invent
missing Factor lineage for a new execution.

For a changed specification, call `create_strategy` with the exact `strategy_family_id`,
`base_strategy_id`, complete non-optimizer specification, the complete ordered `library_factors`,
and a `research_note` explaining the change. Kept members keep their `library_number` and
`direction`. A changed version of an earlier definition with `factor_references` chooses all its
members from the current library list.
This creates a new immutable Strategy in that Family. It never edits the base or previous Runs.
These changes always need a new Strategy: adding, removing or replacing a member or its direction;
changing member order or signal weights; changing ranking, strategy type,
rebalance or another frozen field. Copy the complete base and change only the authorized part.
After a removal the remaining Factors
stay equally weighted unless the user supplied weights.
A plain rerun uses `submit_strategy_backtest` on the existing Strategy with a fresh
`client_request_id` and any explicitly requested dates allowed by the live schema. Omitted dates
use the server's standard defaults. Dates are Run parameters, never Strategy definition fields.
The same Strategy and requested interval can have multiple Runs. Only a retry of the
same operation reuses its ID and parameters; a timeout does not authorize a new operation.

Carry the research goal through definition and Run calls. Make missing choices from the research
context and returned candidates; record why in the decision's `research_note` (`hypothesis` for a
new direction, `change_summary` otherwise). The Run interval does not override weighting,
ranking, direction, or rebalance frozen in the definition. Preserve each historical Run's actual
dates. Read failures as evidence; do not add a compatibility path when a tool
or old identifier is unavailable.

For the full selection and submission procedure, use the primary Skill's Canonical Strategy
Workflow reference. Trading preparation passes the exact Strategy to `$portfolio-building`;
Trading observations belong to `$portfolio-trading-analysis`.
