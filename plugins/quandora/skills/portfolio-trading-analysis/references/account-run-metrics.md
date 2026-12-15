# Account balances and individual Run metrics

Simulation and real Live follow one rule. Account performance tools report equity and its availability.
Returns, PnL, drawdown and Sharpe belong to an exact Run. Never derive an account return
from equity, balance differences, deposits, transfers or a first observed snapshot.
Collateral price moves, external flows and earlier Runs can all change account equity.

## Select the evidence

| Question | Tool and scope | Fields or evidence |
| --- | --- | --- |
| Account valuation | `get_simulation_account_performance(account_id)` or `get_live_account_performance(account_id)`, `scope=ACCOUNT` | `account_equity_usdt`, `account_metric_availability` |
| Simulation available balance | `list_simulation_accounts` | `available_balance_usdt`, `balance_readiness` |
| Live available balance | Current account tools do not expose this field | Report the field as unavailable through these tools. |
| Simulation execution performance | `get_portfolio_trading_run_performance(portfolio_trading_run_id)`, `scope=RUN` | `run_nav_usdt`, `run_net_pnl_usdt`, `run_roi`, `run_metric_unavailable_reasons` |
| Live execution performance | `get_live_account_run_performance(account_id, run_id)`, `scope=RUN` | `run_nav_usdt`, `run_net_pnl_usdt`, `run_roi`, `run_metric_unavailable_reasons` |
| Whole-Run risk | Returned Run risk fields and authoritative Run statistics | Drawdown, Sharpe, observation coverage and readiness |

Account performance tools provide no wallet or available-balance fields.
`list_live_accounts` and `get_live_account` resolve account identity and current execution.
Their current schemas provide no balance fields either. For Live available-balance questions,
report that current account tools do not expose the field. Do not call these identity tools
for balances or infer balances from equity.

For "how is my Live account doing", resolve the account with `list_live_accounts` and
`get_live_account`, then read its current Run's performance. An idle account can have known
balances and historical Run results. Use `list_live_account_runs` to select the relevant
historical execution, identify its start/end period, and resolve ambiguity between Runs.
If the account has no Run, report the available balances and unavailable Run performance.
A missing performance tool or observation never authorizes a calculated account return.

Use whole-Run risk returned by the Run performance tools when available. For Live, read
`get_live_account_facts(account_id, run_id, section="statistics")` for the selected Run's
authoritative daily risk and coverage. For Simulation, use the Run's returned risk fields
and `get_portfolio_trading_equity_curve` with the exact `portfolio_trading_run_id` for
whole-Run daily drawdown. Preserve absent Sharpe and its readiness instead of computing it
from sampled chart points. Follow [Return Curve and Daily Risk](../SKILL.md#return-curve-and-daily-risk)
for daily observation and lookback semantics.

The legacy Live `get_live_account_facts(section="performance")` also remains scoped to the
selected Run.

## Identity and values

Use the returned `scope` and `mode`. Performance `mode=live` means real Live. The legacy
lifecycle alias live=simulation does not apply to these performance tools.
`run_id` identifies a trading execution. `portfolio_run_id` identifies its source research
backtest. For Simulation, input `portfolio_trading_run_id` equals output `run_id`.
For Live, both `account_id` and `run_id` are required and must belong together.
Keep each Run's ROI and PnL separate, including repeated executions of one Portfolio.
Do not sum Run percentages, substitute account-level fields or multiply ROI by leverage.
Ignore retired account return, equity-change and baseline fields in older responses.
Omit those fields from user-facing performance summaries.

Amounts and ROI are decimal strings. `run_roi` is a ratio, so `0.10` means 10% and
`-0.05` means -5%. `run_net_pnl_usdt` and `run_nav_usdt` are USDT amounts.
Preserve exact values for calculations and round only for presentation.

Both scopes include `as_of` and `data_status`. Use source valuation time for freshness.
`STALE` denotes the last available observation. A read does not guarantee a new provider
query or fresh exchange snapshot. PB collection time must not replace source `as_of`.
A known zero (`"0"`) is distinct from null. Preserve missing reasons, observation coverage
and nullable fields. Unavailable history stays unavailable. Never fabricate zero returns
or timestamps.

Name the selected account and exact Run in the answer, give its lifecycle and observation
period, report the Run's canonical performance and risk with meaningful freshness limits,
and present account balances as valuation. Keep research backtest results separate from
observed forward performance. These reads authorize no execution changes.
