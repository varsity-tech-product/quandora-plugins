# Contributing

Before requesting review for a production Plugin change, run the database-free package check:

```bash
python3 scripts/check-production-plugin.py
python3 scripts/test_production_plugin.py
```

The check verifies the declared Quandora version across supported host manifests, the
public package allowlist, required Skill metadata and assets, bounded Codex entry examples,
portable Agent-facing instructions, explicit routing boundaries, user-language output policy, and
search/pagination guidance. It also rejects orphaned Skill scripts, release-process history in
runtime documentation, per-Skill bundled-version copy, retired tool names, and repeated blocking version
probes in normal entry paths.

The public package retains the two fixed-purpose Claude authorization launchers and the four
reviewed production WorkBuddy installation/authorization scripts. These are explicitly allowlisted;
other plugin-root scripts remain rejected. WorkBuddy component hashes and the bootstrap hash in
the installation guide must be updated together when their contents change.

`factor-mining` and `factor-analysis`, and every document they link at any depth, describe the Factor
job only. The check follows those links and fails on the names listed in `FACTOR_JOB_FOREIGN_TEXT`.
Factor and Strategy call orders live in separate files; each is reached only by its own Skills.

The WorkBuddy guide downloads its bootstrap, and passes the bootstrap the installer source, from
one named commit instead of `main`. A copy of the guide that a fetch cache kept after a release
then still runs the scripts its hashes pin. To change a WorkBuddy bootstrap or installer, commit
the script change, run `python3 scripts/pin-workbuddy-scripts.py` to point the guide at that commit
and rewrite the bootstrap hashes, then commit the guide. A file cannot name the commit that contains
it, so this takes two commits. Merge such a pull request with a merge commit so the named commit
stays on `main`. The check requires the named commit to be in `HEAD`'s history and to hold the
working tree's scripts, so CI checks out the full history.

The check is database-free and must remain suitable for pull-request CI.

All eight Skills share `plugins/quandora/references/connection-and-security.md` and
`plugins/quandora/references/failed-mutations.md`, the single rule for failed mutating
calls; its `mutation_outcome` and `confirm_with` fields follow the gateway's contract.
The checks enforce automatic recovery first for incidental failures, bounded read retries, uncertain-mutation safety,
once-per-session installed-metadata release checks, and no user-facing token refresh boilerplate.
Regression tests mutate disposable package copies and require no database or credentials.
The bundled Codex recovery guide must preserve same-host/production-target checks, the
`plugin_not_found` capability fallback, user-only consent and post-login read verification.
Static policy tests do not prove client OAuth recovery: record the actual host scenarios from
`agent-install-guide/verification.md`, and leave unexecuted scenarios explicitly pending.

Account Connection intentionally has no authenticated MCP dependency so it loads before
login, and no research-workflow prerequisite. Deploy Auth's additive `get_quandora_account`
tool before recommending this package; its problem reports also need Auth's
`submit_feedback_report` (contract revision `2026-10-23.feedback-reports`) in the same
environment before publication. Follow
`plugins/quandora/references/account-connection-verification.md` for current-account,
explicit reauthorization, two-account switching, cancellation and host-adoption checks.

The Factor Skills name `run_factor_version`, which production Auth lists only when
`REMOTE_MCP_RUN_FACTOR_VERSION_ENABLED` is on. When it is not listed, the Skills tell the user
that testing an existing version at another horizon is unavailable and never upload source instead.

Codex installs `plugins/quandora-codex/`, a mirror of the shared package without its plugin-root
`plugin.json`, `mcp.json` and `mcp_config.json`. When the root `plugin.json` declares the Agent
Plugins `$schema`, Codex loads the package through that format and binds only a name-order prefix
of the MCP tools (22 or 44 of 137 measured on staging on 2026-11-25); the same package without
those files binds every tool. WorkBuddy and Antigravity still read them from the shared package.
Edit only `plugins/quandora/`, then run `python3 scripts/sync-codex-package.py`; the check rejects
any drift, those root files or symbolic links in the mirror, and a Codex marketplace path other
than the mirror.

Antigravity reads the plugin-root `plugin.json` manifest and `mcp_config.json`. The checks keep
their version in step with the other manifests, pin the production MCP URL, and reject keys
Antigravity would silently drop.

WorkBuddy (and other Agent Plugins hosts) read the same plugin-root `plugin.json` as an
[Agent Plugins](https://agent-plugins.org/specification) manifest. Without its `$schema`,
WorkBuddy rejects the package and silently drops the `quandora` MCP server while still loading
the Skills. With it, MCP servers come only from the Agent Plugins `mcp.json` (`$schema`,
`streamable-http`). The CodeBuddy and Cursor manifests therefore declare the server inline,
and the checks enforce all three.

Production publication promotes the reviewed eight-Skill payload from the staging repository while
preserving the production package identity, MCP/OAuth endpoint, and supported host installation
guides. Update every manifest version together. Publish and verify the package before advancing
the production MCP recommended-version label. Existing hosts must update/reload their package;
publication does not replace local caches. Rollback restores the previous package and matching label.

Release discovery changes must preserve legacy version API semantics and publish backend support
before recommending the new package. Validate an installed old marketplace snapshot upgrading
through host-managed commands. Record installation and loaded-state evidence separately; host
checks unavailable on the test machine remain explicit acceptance gaps. A package content change
requires a fresh version, never rewriting a previously installed release.
