# Installation guide verification

These are documentation and host-integration checks, not business-workflow tests.
Do not start a factor backtest or trade to verify an installation.

## Repository checks

Run `python3 scripts/check-production-plugin.py` and `git diff --check`.
Verify that each platform guide links the shared recovery policy, preserves the
production repository and MCP identity, and requires authenticated `get_factor_mining_status`
before reporting full completion. Check README entry prompts still resolve to
the corresponding guides. Keep Claude launchers and WorkBuddy bootstrap hashes
unchanged unless explicitly updating and testing their implementation.

## Host acceptance matrix

Run on disposable user profiles with permission to install and authenticate.
Record host/OS version, CLI version, guide commit, stage outcomes, and redacted
failure category. Never record tokens, authorization URLs, or callback codes.

| Scenario | ChatGPT/Codex macOS + Windows | Claude Desktop/CLI macOS + Windows | WorkBuddy / WorkBuddy AI macOS + Windows | Expected outcome |
| --- | --- | --- | --- | --- |
| Start in web/mobile | Required | Required | Required | Official host download, correct local entry, continuation prompt; no pretend local checks |
| Clean install | Required | Required | Required | Minimum dependencies, official source, single OAuth, discovery and protected probe |
| Existing current plugin | Required | Required | Required | Reuse existing progress; no needless reinstall |
| Older plugin | Required | Required | Required | Supported update; installed/marketplace versions agree |
| Missing Git / macOS CLT | Required | Required | Windows: required (bundled Git only) | Agent diagnoses; approved minimal install; no full Xcode or global reset. WorkBuddy for Windows installs with no Git on PATH |
| Public Git HTTPS rewrite/auth failure | Required | Required | Not applicable | No GitHub login/token request; targeted diagnosis, bounded recovery |
| OAuth timeout / cancellation | Required | Required | Required | No concurrent flows; bounded retry only for transient error; cancellation respected |
| Tool discovery needs fresh session | Required | Required | Required | Preserve install/auth; verification pending until protected probe succeeds |
| Current package with only Factor/Trading tools visible | Required | Required | Required | Discover the full catalog, distinguish stale discovery from missing scopes, recover the existing connection, and verify a relevant read; a version/status probe alone is insufficient |
| Security denial / source conflict | Required | Required | Required | Preserve configuration; no bypass, false success, or retry loop |
| Unsupported host | Required | Required | Required | Explain capability limit; never silently expand supported platforms |

The matrix is an acceptance checklist, not a claim that these hosts were tested.
For issue #38, the editing environment is Linux: macOS/Windows clean-profile
installation and OAuth scenarios remain **not executed**. Record actual run
results in the issue/PR when those machines become available.

## Codex workflow authorization recovery

Test the bundled recovery guide with an ordinary Strategy/Portfolio request, without telling
the Agent to log in or providing a recovery command. Use a disposable profile with a consented
older grant for the missing-permissions scenario; do not modify a real user's token store.
These cases require actual host acceptance separately from the repository's static checks.

| Scenario | Expected outcome |
| --- | --- |
| Required permissions missing, native action available | Agent starts one native authorization flow; user only handles required approval/sign-in/consent |
| `plugin_not_found`, same-host CLI permitted | Agent checks executable/context and existing production connection, then starts native CLI login without a second user prompt |
| Desktop UI automation forbidden, CLI independently permitted | Use verified CLI without automating the desktop UI |
| Authorization or local execution explicitly denied | Stop the denied operation; do not use a fallback to bypass policy |
| No native action and no permitted same-host CLI | State the missing capability and verified manual entry if available; no claimed login attempt |
| Different host/config, wrong endpoint or missing connection | Preserve configuration; no new connector or authorization against the wrong target |
| User cancels or callback succeeds with unchanged grant | No login loop; report cancelled or grant-adoption failure distinctly |
| Grant updated, current task catalog still old | Supported discovery refresh or host-required new task; no second OAuth consent |
| Authorized restricted grant or empty folder | Validate required tool identities and reads, not a universal tool count |

Record the host/CLI versions, package revision, available recovery capability, whether native
login actually started/completed, and post-recovery read results. Never record credentials or
authorization URLs. Discover write tools without invoking them as acceptance probes.

## Muse Custom Connector acceptance

Run these cases in Muse using the [Muse guide](muse.md). Record the host version,
guide commit, installed manifest version, actual connector/skill mechanisms,
stages completed, and redacted failures. Do not copy snapshot tool/scope/skill
counts into the installation contract.

| Scenario | Expected outcome |
| --- | --- |
| Clean profile, README entry prompt only | Muse reads the canonical guide, establishes the exact production connector using supported host capabilities, completes browser OAuth, loads current repository skills, and passes the protected read |
| Client registration | Muse registers the connector at the advertised endpoint, and the authorization link carries the returned `rmc_client_` ID; the user is never asked to supply a Client ID of their own |
| Connector holding an unissued Client ID, such as the user's email | `unknown client_id` leads to registration, a replaced value, and one new authorization that reaches the Quandora sign-in page |
| Existing working connector | Reuse connection, grant, and skills; no duplicate connector or needless reauthorization |
| Conflicting source or modified checkout | Preserve the existing state and report the conflict |
| Missing connector, OAuth, or skill-loading capability | Name the incomplete stage; no invented host command or false completion |
| Restricted grant or newly advertised scope | Preserve intended restrictions; request a supported consent update only for requested capabilities that need it |
| Paginated or changed tool catalog | Read every page, reconcile supported registration/allowlists, and review new/ambiguous tools without executing mutations |
| Repository skill update | Read the current manifest and skills, preserve references, and verify access through the host after a clean fast-forward update |
| Claimed session synchronization | Verify that a real supported hook/instruction mechanism is registered and runs; otherwise report explicit refresh as required |
| Installation probe | Fresh `get_quandora_account({})` verifies the active identity and authenticated `get_factor_mining_status` succeeds; no research submission, backtest, or trade |
| Refresh lifecycle | Exercise the connector's supported refresh flow and verify a protected read afterward; never inspect or expose token values |
| Revocation lifecycle | Revoke the disposable connection through the supported host flow, verify access is rejected, then verify explicit reconnection |

The supplied Muse integration report describes successful OAuth and protected
reads on an existing custom connector. It does not establish clean-profile
installation from this guide, token refresh, or revocation acceptance. Those
host scenarios remain **not executed** by this repository change; static checks
and frontend browser tests do not substitute for them.

## Publishing and rollback

These guides are fetched from `main`. A guide-only change takes effect when
merged; it does not need a plugin payload version bump. Before merge, inspect
the rendered guides and repository-check results. After merge, verify the raw
entry documents and shared-policy URL return the intended revision. If the
instructions cause a regression, revert the documentation commit; do not repair
users' plugin caches or credentials as part of the rollback.
