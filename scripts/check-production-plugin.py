#!/usr/bin/env python3
"""Validate portable, Agent-facing invariants for the production Plugin package."""

from __future__ import annotations

import json
import hashlib
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
PLUGIN_ROOT = REPOSITORY_ROOT / "plugins" / "quandora"
SKILLS_ROOT = PLUGIN_ROOT / "skills"
REQUIRED_SKILLS = {
    "account-connection",
    "factor-analysis",
    "factor-mining",
    "portfolio-trading-analysis",
    "strategy-analysis",
    "strategy-building",
    "portfolio-building",
    "portfolio-analysis",
}
ALLOWED_REPOSITORY_ROOT_ENTRIES = {
    ".gitbook",
    "SUMMARY.md",
    "agent-install-guide",
    "llms.txt",
    ".agents",
    ".claude-plugin",
    ".codebuddy-plugin",
    ".cursor-plugin",
    ".github",
    ".gitignore",
    "CONTRIBUTING.md",
    "LICENSE",
    "README.md",
    "assets",
    "kimi.plugin.json",
    "plugins",
    "scripts",
}
ALLOWED_PLUGIN_ROOT_ENTRIES = {
    ".claude-plugin",
    ".codebuddy-plugin",
    ".codex-plugin",
    ".cursor-plugin",
    ".mcp.json",
    "README.md",
    "assets",
    "mcp.json",
    "mcp_config.json",
    "plugin.json",
    "scripts",
    "skills",
    "references",
}
ALLOWED_SKILL_ENTRIES = {"SKILL.md", "agents", "assets", "references", "scripts"}
CLAUDE_PLUGIN_SUPPORT_SCRIPTS = {
    "claude-mcp-login-macos.sh",
    "claude-mcp-login-windows.ps1",
}
PRODUCTION_SUPPORT_SCRIPTS = CLAUDE_PLUGIN_SUPPORT_SCRIPTS | {
    'workbuddy-cn-install-macos.js',
    'workbuddy-cn-bootstrap-macos.sh',
    'workbuddy-cn-install-windows.js',
    'workbuddy-cn-bootstrap-windows.ps1',
    'workbuddy-mcp-login-macos.sh',
    'workbuddy-mcp-login-windows.ps1',
}
# Each WorkBuddy bootstrap pins its installer's SHA-256 with this assignment pattern.
WORKBUDDY_PLATFORM_SCRIPTS = (
    ("workbuddy-cn-bootstrap-macos.sh", "workbuddy-cn-install-macos.js", "INSTALLER_SHA256='{}'"),
    ("workbuddy-cn-bootstrap-windows.ps1", "workbuddy-cn-install-windows.js", "$InstallerSha256 = '{}'"),
)
# The WorkBuddy guide downloads its bootstrap, and passes the bootstrap the installer source, from one
# commit rather than `main`: a stale cached copy of the guide then still gets the scripts its hashes
# pin. scripts/pin-workbuddy-scripts.py rewrites the commit and the bootstrap hashes.
WORKBUDDY_GUIDE = REPOSITORY_ROOT / "agent-install-guide" / "workbuddy-cn.md"
WORKBUDDY_SCRIPT_REF = re.compile(
    r"varsity-tech-product/quandora-plugins/(?:blob/)?([^/\s'\"]+)/plugins/quandora/scripts(?=/workbuddy-|['\"])"
)
# WorkBuddy's WebFetch goes through a remote fetch service that served a stale guide for at least
# 26 minutes after a push. The install request has the Agent download the guide with curl, which
# reads raw GitHub directly like the bootstrap download does.
WORKBUDDY_GUIDE_URL = (
    "https://raw.githubusercontent.com/varsity-tech-product/quandora-plugins/main/agent-install-guide/workbuddy-cn.md"
)
WORKBUDDY_PROMPT_OPENING = (
    f"Download {WORKBUDDY_GUIDE_URL} with curl in your shell tool (the Bash tool on Windows) "
    "instead of WebFetch, read it completely,"
)
WORKBUDDY_SCRIPT_BASE_HANDOFFS = (
    'QUANDORA_WORKBUDDY_SCRIPT_BASE_URL="$quandora_scripts" /bin/sh "$quandora_bootstrap"',
    "$env:QUANDORA_WORKBUDDY_SCRIPT_BASE_URL = $quandoraScripts",
)
PUBLIC_PROSE_CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
MAX_MAIN_SKILL_LINES = 220
MAX_CODEX_DEFAULT_PROMPT_CHARS = 128
PORTFOLIO_RESULT_METRIC_MARKERS = (
    "net_profit_pct",
    "annual_return_pct",
    "annual_std",
    "max_drawdown_pct",
)
PORTFOLIO_SOURCE_EVIDENCE_MARKERS = (
    "operation.portfolio.manage", "preparing_sources", "one to five", "100000", "summary",
    "equity_curve.points[].t", "equity_curve.points[].value",
    "source_result_evidence_unavailable",
    "run.automatic_paper", "source_portfolio_run_id", "portfolio_trading_run_id",
    "base_portfolio_id",
)
PORTFOLIO_WINDOW_GUIDANCE_MARKERS = (
    "`2022-01-01` through the last complete UTC month end",
    "or from `2024-01-01` on `hyperliquid`",
    "frozen at first acceptance",
    "recovery retain that accepted cutoff even when the month changes",
    "Leave dates omitted",
    "do not insert a remembered month-end or pre-submit component Runs locally",
    "Preserve historical Run dates as returned",
    "never shorten the interval or report a result as ready without sufficient evidence",
)
STRATEGY_CALLER_BOUNDARY_GUIDANCE_MARKERS = (
    "`caller_supplied_fields`",
    "the sole request boundary",
    "Do not copy server-managed values into proposed inputs",
    "do not add any field absent from the live submit schema",
    "Do not ask for confirmation of server-managed fields",
)
STRATEGY_WINDOW_GUIDANCE_MARKERS = (
    "Optional `start_date` and `end_date`",
    "Preserve explicit dates unchanged",
    "dates belong to the Run, not the Strategy definition",
    "Omitted dates default to `2022-01-01` through the last complete UTC month end",
    "do not silently submit a different period",
    "Do not remove rejected dates and resubmit unless the user accepts",
    "A changed period requires a new request identity",
    "even across UTC month boundaries",
    "Preserve historical Run dates as returned",
)

STRATEGY_SERVER_VALUE_GUIDANCE_MARKERS = (
    "`initial_cash=100000`",
    "`taker_fee_rate=0.0004`",
    "`maker_fee_rate=0.0002`",
    "`attribution=true`",
)
# Agents recommend only equal weights; non-equal weights come from the user and stay labeled.
STRATEGY_EQUAL_WEIGHT_MARKERS = (
    "Every Strategy you design or recommend uses equal Factor weights",
    "user-specified, never an AI recommendation",
    "Never search for, recommend or pick in-sample best weights",
)
PORTFOLIO_EQUAL_WEIGHT_MARKERS = (
    "Every Portfolio you design or recommend uses equal initial capital",
    "Never recommend maximum-Sharpe, minimum-variance, inverse-volatility, risk-parity, "
    "target-volatility or other in-sample-optimized weights",
    "user-specified, not an AI recommendation",
)
RETIRED_WEIGHT_RECOMMENDATIONS = (
    "explained risk budget",
    "are research candidates to compare with equal capital",
    "factor removal or reweighting",
)
ROUTING_MARKERS = {
    "account-connection": (
        "Do not use for Factor",
        "Never file a report on your own",
        "Never include credentials",
        "never guess one",
        "do not retry in a loop",
    ),
    "factor-analysis": ("Do not use for creating", "$factor-mining"),
    "factor-mining": ("Do not use for deep diagnosis", "$factor-analysis"),
    "portfolio-trading-analysis": ("Do not use to create", "$strategy-building", "$portfolio-building"),
    "strategy-analysis": ("Do not use to compose", "$strategy-building"),
    "strategy-building": (
        "Do not use for multi-Strategy Portfolio",
        "$portfolio-building",
        "$portfolio-trading-analysis",
        "$strategy-analysis",
    ),
    "portfolio-building": ("Do not use for single-Strategy", "$strategy-building", "$portfolio-trading-analysis"),
    "portfolio-analysis": ("Do not use to select", "$portfolio-building", "$strategy-analysis", "$portfolio-trading-analysis"),
}
INTRADAY_CONTRACT_MARKERS = {
    "factor-mining": (
        "`runtime_rules.data_availability.binance_intraday`",
        "`runtime_rules.research_guidance`",
        "`upstream_pipeline_version`",
        "`source_date == as_of_date - 1 day`",
        "Do not keep a separate 86-field",
        "`trade_vol_max_b` and `trade_vol_max_s` are not excluded",
        "selected public Task's returned research fields",
    ),
    "factor-analysis": (
        "`get_factor_plugin_contract`",
        "`data_columns[].upstream_pipeline_version`",
        "current global 86-field semantics",
        "Large trades are not automatically smart money",
        "not evidence that a historical row had arrived",
        "pre-00:02 UTC publication SLA is not proof of historical arrival",
    ),
    "strategy-building": (
        "Strategy construction consumes library entries by number",
        "86-field semantic registry",
        "apply an additional date shift",
    ),
    "strategy-analysis": (
        "Factor input definitions and D/D+1 alignment",
        "current Factor Plugin Contract proves what data was available",
    ),
    "portfolio-building": (
        "must not copy the `binance_intraday` field registry",
        "preserve the retained StrategyRun evidence",
    ),
    "portfolio-trading-analysis": (
        "realign the D feature row to D+1",
        "publication SLA as an arrival guarantee",
        "validates every required history column and bar before Lean execution",
        "does not silently filter that symbol into a smaller universe",
    ),
}
CANONICAL_TOOL_OWNERS = {
    "account-connection": {"get_quandora_account", "submit_feedback_report"},
    "factor-mining": {
        "download_result_bundle",
        "get_factor_mining_status",
        "list_factor_mining_tasks",
        "get_factor_plugin_contract",
        "create_factor_task_session",
        "create_custom_factor_session",
        "validate_factor_plugin",
        "get_factor_dedup_context",
        "submit_factor_backtest",
        "submit_factor_research",
        "continue_factor_backtest",
        "run_factor_version",
        "get_factor_reversal",
        "list_owned_factor_families",
        "get_factor_family_history",
        "get_quandora_guidance",
        "check_quandora_plugin_version",
    },
    "factor-analysis": {
        "get_factor_backtest_window_cards",
        "get_factor_backtest_chart_data",
        "get_factor_backtest_source",
        "create_factor_chart_download",
        "read_factor_chart_chunk",
        "get_official_factor_window_cards",
        "get_official_factor_chart_data",
        "get_official_factor_source",
        "compare_factor_runs",
        "rank_similar_factors",
        "cluster_owned_factors",
        "rank_similar_official_factors",
        "compare_with_official_factors",
        "list_library_corrections",
        "replace_factor_library_classification",
    },
    "strategy-building": {
        "create_strategy",
        "create_strategy_family",
        "get_strategy",
        "get_strategy_backtest",
        "get_strategy_capabilities",
        "get_strategy_family",
        "list_strategies",
        "list_strategy_backtests",
        "list_strategy_families",
        "list_strategy_library_factors",
        "rank_similar_library_factors",
        "submit_strategy_backtest",
    },
    "strategy-analysis": {
        "get_strategy_backtest_artifact",
        "get_strategy_backtest_analysis_data",
        "create_strategy_artifact_download",
    },
    "portfolio-building": {
        "create_portfolio",
        "create_portfolio_family",
        "create_portfolio_share",
        "get_portfolio",
        "get_portfolio_backtest",
        "get_portfolio_family",
        "get_portfolio_share",
        "get_portfolio_share_research",
        "list_portfolio_share_runs", "get_portfolio_share_strategy_research",
        "get_portfolio_share_factor_research", "read_portfolio_share_research_artifact",
        "list_portfolio_backtests",
        "list_portfolio_families",
        "list_portfolio_shares",
        "list_portfolios",
        "list_community_portfolios", "get_community_portfolio", "list_community_portfolio_runs",
        "get_community_portfolio_research",
        "get_community_strategy_research", "get_community_factor_research", "read_community_research_artifact",
        "publish_portfolio_to_community", "get_portfolio_sharing", "share_portfolio_with_user",
        "extend_portfolio_share", "update_portfolio_share_intro", "set_portfolio_favorite", "list_favorite_portfolios",
        "submit_portfolio_backtest",
        "search_portfolio_share_recipients",
    },
    "portfolio-analysis": {
        "get_portfolio_backtest_result",
    },
    "portfolio-trading-analysis": {
        "create_and_start_simulation_account", "get_simulation_account_operation", "continue_simulation_account_operation",
        "rename_simulation_account", "archive_simulation_account", "restore_simulation_account",
        "list_live_accounts", "get_live_account", "list_live_account_runs", "get_live_account_run", "get_live_account_facts",
        "get_portfolio_trading_equity_curve",
        "get_portfolio_trading_run",
        "list_portfolio_trading_equity_points",
        "list_portfolio_trading_position_snapshots",
        "list_portfolio_trading_runs",
        "list_portfolio_trading_signals",
        "start_portfolio_trading_run",
        "stop_portfolio_trading_run",
        "list_simulation_accounts", "create_simulation_account", "start_simulation_account_run",
        "pause_portfolio_trading_run", "resume_portfolio_trading_run",
        "get_portfolio_net_snapshot", "list_portfolio_net_equity_points",
        "list_portfolio_net_fills", "list_portfolio_net_position_cycles",
    },
}
RETIRED_TOOL_NAMES = {
    # Factor reversal is retired: QuantAI evaluates each Factor's direction and Strategies apply it.
    "reverse_factor",
    # Deprecated Folder aliases (quandora-auth-service#310); skills use the Family names.
    "create_strategy_folder", "get_strategy_folder", "list_strategy_folders",
    "create_portfolio_folder", "get_portfolio_folder", "list_portfolio_folders",
    "strategy_folder_id", "portfolio_folder_id", "factor_folder_id",
    # Pre-canonical Factor identifiers (quandora-auth-service#325): factor_id is always the
    # immutable Factor, factor_family_id the Family and factor_run_id the run.
    "factor_version_id", "parent_version_id", "base_factor_version_id",
    "source_factor_backtest_run_id", "include_factor_ids", "unresolved_factor_ids", "factor_ids",
    "list_shared_strategy_factor_candidates", "admit_shared_strategy_factor",
    "redeem_portfolio_share", "create_live_account", "prepare_live_portfolio_run",
    "estimate_live_portfolio_capital", "start_live_portfolio_run", "stop_live_portfolio_run",
    "import_strategy_factor", "get_strategy_factor_import",
    "ImportStrategyFactor", "BeginStrategyFactorImport", "GetStrategyFactorImport",
    "operation.strategy.factor.import",
    "fm_status", "fm_list_tasks", "fm_get_contract", "fm_task_session",
    "fm_custom_sess", "fm_validate", "fm_dedup_context", "fm_run_backtest",
    "fm_resume_run", "fm_window_cards", "fm_chart_data", "fm_run_source",
    "fm_png_ticket", "fm_raw_ticket", "fm_bundle_ticket", "fm_bundle_chunk",
    "fm_png_chunk", "fm_list_factors", "fm_get_history", "of_window_cards",
    "of_chart_data", "of_run_source", "of_bundle_ticket", "of_bundle_chunk",
    "qd_get_guidance", "qd_plugin_ver", "sb_get_contract", "sb_list_eligible",
    "sb_factor_detail", "sb_shared_list", "sb_shared_add", "sb_import_factor",
    "sb_submit_run", "sb_list_runs", "sb_get_run", "sb_resume_run",
    "sb_rerun_run", "sb_get_artifact", "sb_analysis_data", "sb_file_ticket",
    "sb_bundle_ticket", "sb_bundle_chunk", "pt_src_create", "pt_src_revise",
    "pt_src_def_get", "pt_src_ver_get", "pt_src_bt_submit", "pt_list_sources",
    "pt_get_source", "pt_list_runs", "pt_get_run", "pt_submit_run",
    "pt_get_portfolio", "pt_list_pos", "pt_get_equity", "pt_list_fills",
    "pt_list_funding", "pt_get_code", "pt_stop_run", "pt_sp_list",
    "pt_sp_create", "pt_sp_revise", "pt_sp_get", "pt_sp_version",
    "pt_sp_bt_submit", "pt_sp_bt_get", "pt_sp_bt_result", "pt_sp_run_submit",
    "pt_sp_run_get", "pt_sp_run_stop",
    "submit_strategy_portfolio_backtest", "get_strategy_portfolio_backtest",
    "get_strategy_portfolio_backtest_result",
    "continue_strategy_backtest",
    "create_strategy_portfolio",
    "get_paper_trade",
    "get_paper_trade_equity_curve",
    "get_paper_trade_source",
    "get_paper_trade_strategy_code",
    "get_strategy_portfolio",
    "get_strategy_portfolio_evaluation",
    "get_strategy_portfolio_evaluation_result",
    "get_strategy_portfolio_paper_trade",
    "get_strategy_portfolio_version",
    "get_strategy_version",
    "list_closed_paper_trade_positions",
    "list_eligible_strategy_portfolio_source_runs",
    "list_paper_trade_fills",
    "list_paper_trade_funding",
    "list_paper_trade_sources",
    "list_paper_trades",
    "list_strategy_portfolios",
    "refresh_paper_trade_account_snapshot",
    "rerun_strategy_backtest",
    "revise_strategy",
    "revise_strategy_portfolio",
    "start_paper_trade",
    "start_strategy_portfolio_paper_trade",
    "stop_paper_trade",
    "stop_strategy_portfolio_paper_trade",
    "submit_adhoc_strategy_backtest",
    "submit_strategy_portfolio_evaluation",
}
# Shared Portfolio pages are view-only; the Share Bundle kind was removed from
# download_result_bundle (quandora-auth-service#337).
RETIRED_RESULT_BUNDLE_KINDS = {"portfolio_share"}
DIRECT_VERSION_MANIFESTS = (
    REPOSITORY_ROOT / "kimi.plugin.json",
    PLUGIN_ROOT / ".claude-plugin" / "plugin.json",
    PLUGIN_ROOT / ".codebuddy-plugin" / "plugin.json",
    PLUGIN_ROOT / ".codex-plugin" / "plugin.json",
    PLUGIN_ROOT / ".cursor-plugin" / "plugin.json",
    PLUGIN_ROOT / "plugin.json",
)
MARKETPLACE_MANIFESTS = (
    REPOSITORY_ROOT / ".claude-plugin" / "marketplace.json",
    REPOSITORY_ROOT / ".codebuddy-plugin" / "marketplace.json",
)
PORTFOLIO_METADATA_MANIFESTS = (
    REPOSITORY_ROOT / ".claude-plugin" / "marketplace.json",
    REPOSITORY_ROOT / ".codebuddy-plugin" / "marketplace.json",
    REPOSITORY_ROOT / ".cursor-plugin" / "marketplace.json",
    REPOSITORY_ROOT / "kimi.plugin.json",
    PLUGIN_ROOT / ".claude-plugin" / "plugin.json",
    PLUGIN_ROOT / ".codebuddy-plugin" / "plugin.json",
    PLUGIN_ROOT / ".codex-plugin" / "plugin.json",
    PLUGIN_ROOT / ".cursor-plugin" / "plugin.json",
    PLUGIN_ROOT / "plugin.json",
)
# Antigravity reads the plugin-root plugin.json and mcp_config.json and silently drops unknown keys.
PRODUCTION_MCP_SERVER = "quandora"
PRODUCTION_MCP_URL = "https://mcp.quandora.ai/quant"
ANTIGRAVITY_MANIFEST_KEYS = {
    "$schema", "name", "displayName", "description", "logo", "suggestedPrompts", "version",
    "author", "homepage", "repository", "disabled",
}
ANTIGRAVITY_MCP_SERVER_KEYS = {
    "command", "args", "env", "cwd", "url", "headers", "disabled", "variables",
}
# WorkBuddy (and other Agent Plugins hosts) read the same plugin-root plugin.json as an
# Agent Plugins manifest. Without this $schema WorkBuddy rejects the package and silently
# drops its MCP server; with it, MCP servers come only from the Agent Plugins mcp.json.
AGENT_PLUGIN_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
AGENT_MCP_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"
AGENT_MCP_REMOTE_SERVER_KEYS = {"type", "url", "headers"}
# These host manifests used to point at mcp.json; they now declare the server inline so
# they never read the Agent Plugins format.
INLINE_MCP_MANIFESTS = (
    PLUGIN_ROOT / ".codebuddy-plugin" / "plugin.json",
    PLUGIN_ROOT / ".cursor-plugin" / "plugin.json",
)
# Codex reads a plugin whose root plugin.json declares the Agent Plugins $schema through that format
# and then binds only a name-order prefix of its MCP tools (22 or 44 of 137 measured on staging,
# 2026-11-25); the same package without those root files binds every tool. WorkBuddy and Antigravity
# need them, so Codex installs a mirror of the shared package without them
# (scripts/sync-codex-package.py).
CODEX_PACKAGE_ROOT = REPOSITORY_ROOT / "plugins" / "quandora-codex"
CODEX_PACKAGE_PATH = "./plugins/quandora-codex"
CODEX_EXCLUDED_ROOT_FILES = frozenset({"plugin.json", "mcp.json", "mcp_config.json"})
CODEX_MARKETPLACE = REPOSITORY_ROOT / ".agents" / "plugins" / "marketplace.json"
FORBIDDEN_RUNTIME_MARKDOWN = {
    "/Users/": "workstation-specific POSIX path",
    "C:\\Users\\": "workstation-specific Windows path",
    "quandora-results/": "obsolete local result root",
    "10 MiB ZIP cap": "stale client-wide bundle cap",
    "at most 40 chunk calls": "stale fixed chunk-call cap",
    "Bundled plugin version:": "release version coupled to Skill instructions",
    "Release invariant:": "release-process history in user-facing documentation",
    "## Release Order": "deployment sequencing in user-facing documentation",
    "StrategyVersion": "removed Strategy identity layer",
    "PortfolioVersion": "removed Portfolio identity layer",
    "strategy_version_id": "removed Strategy selector",
    "portfolio_version_id": "removed Portfolio selector",
    "automatically provisions Paper": "backtest-driven automatic Paper claim",
    "Paper provisioning after a Portfolio backtest": "backtest-driven automatic Paper claim",
}
SEARCH_DISCOVERY_SKILLS = {
    "factor-analysis",
    "factor-mining",
    "portfolio-trading-analysis",
    "strategy-analysis",
    "strategy-building",
    "portfolio-building",
    "portfolio-analysis",
}
REQUIRED_RESULT_DESTINATIONS = {
    PLUGIN_ROOT / "README.md": (
        "Quandora result/factor/<factor_slug>.zip",
        "Quandora result/strategy/<strategy_slug>.zip",
    ),
    SKILLS_ROOT / "factor-mining" / "SKILL.md": (
        "Quandora result/factor/<factor_slug>.zip",
        "never silently fall back to a generic `factor` slug",
    ),
    SKILLS_ROOT / "strategy-building" / "SKILL.md": (
        "Quandora result/strategy/<strategy_slug>.zip",
    ),
}
MANDATORY_VERSION_PROBE_PATTERNS = (
    re.compile(r"^##\s+Plugin Version Reminder\s*$", re.MULTILINE | re.IGNORECASE),
    re.compile(r"first entry.{0,400}check_quandora_plugin_version", re.DOTALL | re.IGNORECASE),
    re.compile(
        r"check_quandora_plugin_version.{0,240}(before the business entry point|before the business action)",
        re.DOTALL | re.IGNORECASE,
    ),
)


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"{path.relative_to(REPOSITORY_ROOT)}: invalid JSON: {exc}") from exc


def _direct_version(path: Path) -> str | None:
    document = _load_json(path)
    if not isinstance(document, dict):
        return None
    version = document.get("version")
    return version if isinstance(version, str) and version else None


def _marketplace_versions(path: Path) -> list[str]:
    document = _load_json(path)
    if not isinstance(document, dict):
        return []
    versions = []
    root_version = document.get("version")
    if isinstance(root_version, str) and root_version:
        versions.append(root_version)
    plugins = document.get("plugins")
    if isinstance(plugins, list):
        staging = [
            item
            for item in plugins
            if isinstance(item, dict) and item.get("name") == "quandora"
        ]
        if len(staging) == 1 and isinstance(staging[0].get("version"), str):
            versions.append(staging[0]["version"])
    return versions


def _check_manifests(errors: list[str]) -> str | None:
    recorded: list[tuple[Path, str]] = []
    for path in DIRECT_VERSION_MANIFESTS:
        version = _direct_version(path)
        if version is None:
            errors.append(f"{path.relative_to(REPOSITORY_ROOT)}: missing top-level version")
        else:
            recorded.append((path, version))

    for path in MARKETPLACE_MANIFESTS:
        versions = _marketplace_versions(path)
        if len(versions) != 2:
            errors.append(
                f"{path.relative_to(REPOSITORY_ROOT)}: expected marketplace and "
                "quandora versions"
            )
        else:
            recorded.extend((path, version) for version in versions)

    distinct = {version for _, version in recorded}
    if len(distinct) != 1:
        rendered = ", ".join(
            f"{path.relative_to(REPOSITORY_ROOT)}={version}" for path, version in recorded
        )
        errors.append(f"Plugin version drift: {rendered}")
        return None

    for path in PORTFOLIO_METADATA_MANIFESTS:
        manifest_text = path.read_text(encoding="utf-8")
        for label in ("Portfolio Building", "Portfolio Analysis", "Portfolio Trading Analysis"):
            if label not in manifest_text:
                errors.append(f"{path.relative_to(REPOSITORY_ROOT)}: metadata omits {label}")
        if "Staging Quandora" in manifest_text:
            errors.append(
                f"{path.relative_to(REPOSITORY_ROOT)}: use the canonical Quandora name"
            )
        if ('"keywords"' in manifest_text or '"tags"' in manifest_text) and (
            '"strategy-building"' not in manifest_text
        ):
            errors.append(
                f"{path.relative_to(REPOSITORY_ROOT)}: discovery metadata omits "
                "strategy-building"
            )

    codex = _load_json(PLUGIN_ROOT / ".codex-plugin" / "plugin.json")
    prompts = codex.get("interface", {}).get("defaultPrompt") if isinstance(codex, dict) else None
    if not isinstance(prompts, list) or not 1 <= len(prompts) <= 3:
        errors.append(
            "plugins/quandora/.codex-plugin/plugin.json: "
            "defaultPrompt must contain 1-3 production entry examples"
        )
    elif not all(isinstance(prompt, str) and prompt.strip() for prompt in prompts):
        errors.append("Codex defaultPrompt entries must be non-empty strings")
    else:
        for index, prompt in enumerate(prompts):
            if len(prompt) > MAX_CODEX_DEFAULT_PROMPT_CHARS:
                errors.append(
                    "plugins/quandora/.codex-plugin/plugin.json: "
                    f"defaultPrompt[{index}] exceeds the "
                    f"{MAX_CODEX_DEFAULT_PROMPT_CHARS}-character Codex limit"
                )

    return next(iter(distinct), None)


def _check_antigravity_manifest(errors: list[str]) -> None:
    manifest_path = PLUGIN_ROOT / "plugin.json"
    manifest = _load_json(manifest_path)
    label = "plugins/quandora/plugin.json"
    if not isinstance(manifest, dict):
        errors.append(f"{label}: Antigravity manifest must be a JSON object")
    else:
        if manifest.get("name") != "quandora":
            errors.append(f"{label}: Antigravity plugin name must be quandora")
        unknown = sorted(set(manifest) - ANTIGRAVITY_MANIFEST_KEYS)
        if unknown:
            errors.append(f"{label}: unsupported Antigravity manifest keys {unknown}")
        logo = manifest.get("logo")
        if not isinstance(logo, str) or not (PLUGIN_ROOT / logo).is_file():
            errors.append(f"{label}: Antigravity logo must be a bundled relative path")
        prompts = manifest.get("suggestedPrompts")
        if not isinstance(prompts, list) or not 1 <= len(prompts) <= 3:
            errors.append(f"{label}: suggestedPrompts must contain 1-3 entries")

    config = _load_json(PLUGIN_ROOT / "mcp_config.json")
    label = "plugins/quandora/mcp_config.json"
    servers = config.get("mcpServers") if isinstance(config, dict) else None
    if not isinstance(servers, dict) or set(servers) != {PRODUCTION_MCP_SERVER}:
        errors.append(f"{label}: must declare exactly the {PRODUCTION_MCP_SERVER} MCP server")
        return
    server = servers[PRODUCTION_MCP_SERVER]
    if not isinstance(server, dict) or server.get("url") != PRODUCTION_MCP_URL:
        errors.append(f"{label}: {PRODUCTION_MCP_SERVER} must use {PRODUCTION_MCP_URL}")
        return
    unknown = sorted(set(server) - ANTIGRAVITY_MCP_SERVER_KEYS)
    if unknown:
        errors.append(f"{label}: unsupported Antigravity MCP server keys {unknown}")


def _check_agent_plugins_package(errors: list[str]) -> None:
    label = "plugins/quandora/plugin.json"
    manifest = _load_json(PLUGIN_ROOT / "plugin.json")
    if not isinstance(manifest, dict) or manifest.get("$schema") != AGENT_PLUGIN_SCHEMA:
        errors.append(f"{label}: plugin-root manifest must declare the Agent Plugins $schema")

    label = "plugins/quandora/mcp.json"
    config = _load_json(PLUGIN_ROOT / "mcp.json")
    servers = config.get("mcpServers") if isinstance(config, dict) else None
    if (
        not isinstance(config, dict)
        or set(config) != {"$schema", "mcpServers"}
        or config.get("$schema") != AGENT_MCP_SCHEMA
        or not isinstance(servers, dict)
        or set(servers) != {PRODUCTION_MCP_SERVER}
    ):
        errors.append(
            f"{label}: must be an Agent Plugins mcp.json declaring only "
            f"the {PRODUCTION_MCP_SERVER} MCP server"
        )
    else:
        server = servers[PRODUCTION_MCP_SERVER]
        if (
            not isinstance(server, dict)
            or server.get("type") != "streamable-http"
            or server.get("url") != PRODUCTION_MCP_URL
            or set(server) - AGENT_MCP_REMOTE_SERVER_KEYS
        ):
            errors.append(
                f"{label}: {PRODUCTION_MCP_SERVER} must be a streamable-http server at "
                f"{PRODUCTION_MCP_URL} using only type, url and headers"
            )

    for path in INLINE_MCP_MANIFESTS:
        data = _load_json(path)
        inline = data.get("mcpServers") if isinstance(data, dict) else None
        server = inline.get(PRODUCTION_MCP_SERVER) if isinstance(inline, dict) else None
        if (
            set(inline or {}) != {PRODUCTION_MCP_SERVER}
            or not isinstance(server, dict)
            or server.get("url") != PRODUCTION_MCP_URL
        ):
            errors.append(
                f"{path.relative_to(REPOSITORY_ROOT)}: declare the {PRODUCTION_MCP_SERVER} "
                "MCP server inline; mcp.json uses the Agent Plugins format"
            )


def _check_package_shape(errors: list[str]) -> None:
    for entry in REPOSITORY_ROOT.iterdir():
        if entry.name == ".git":
            continue
        if entry.name not in ALLOWED_REPOSITORY_ROOT_ENTRIES:
            errors.append(
                f"{entry.name}: undeclared repository-root package or maintainer entry"
            )

    for entry in PLUGIN_ROOT.iterdir():
        if entry.name not in ALLOWED_PLUGIN_ROOT_ENTRIES:
            errors.append(
                f"plugins/quandora/{entry.name}: undeclared public package entry"
            )

    plugin_scripts = PLUGIN_ROOT / "scripts"
    unsupported_script_entries = (
        sorted(
            path.name
            for path in plugin_scripts.iterdir()
            if path.is_symlink() or not path.is_file()
        )
        if plugin_scripts.is_dir()
        else []
    )
    if unsupported_script_entries:
        errors.append(
            "plugins/quandora/scripts: only regular files are allowed; "
            f"unsupported={unsupported_script_entries}"
        )
    actual_plugin_scripts = (
        {
            path.name
            for path in plugin_scripts.iterdir()
            if path.is_file() and not path.is_symlink()
        }
        if plugin_scripts.is_dir()
        else set()
    )
    if actual_plugin_scripts != PRODUCTION_SUPPORT_SCRIPTS:
        missing = sorted(PRODUCTION_SUPPORT_SCRIPTS - actual_plugin_scripts)
        unexpected = sorted(actual_plugin_scripts - PRODUCTION_SUPPORT_SCRIPTS)
        errors.append(
            "plugins/quandora/scripts: expected only the documented production "
            f"authorization launchers; missing={missing}, unexpected={unexpected}"
        )
    else:
        package_readmes = (
            REPOSITORY_ROOT / "README.md",
            PLUGIN_ROOT / "README.md",
        )
        for script_name in sorted(CLAUDE_PLUGIN_SUPPORT_SCRIPTS):
            script_path = plugin_scripts / script_name
            script_text = script_path.read_text(encoding="utf-8")
            if "plugin:quandora:quandora" not in script_text:
                errors.append(
                    f"{script_path.relative_to(REPOSITORY_ROOT)}: launcher must remain "
                    "bound to the plugin-managed production MCP identity"
                )
            for readme in package_readmes:
                if script_name not in readme.read_text(encoding="utf-8"):
                    errors.append(
                        f"{readme.relative_to(REPOSITORY_ROOT)}: documented Claude "
                        f"authorization bridge omits {script_name!r}"
                    )
        macos_launcher = plugin_scripts / "claude-mcp-login-macos.sh"
        if macos_launcher.stat().st_mode & 0o111 == 0:
            errors.append(
                "plugins/quandora/scripts/claude-mcp-login-macos.sh: "
                "launcher must remain executable"
            )

    for skill_dir in sorted(path for path in SKILLS_ROOT.iterdir() if path.is_dir()):
        for entry in skill_dir.iterdir():
            if entry.name not in ALLOWED_SKILL_ENTRIES:
                errors.append(
                    f"{entry.relative_to(REPOSITORY_ROOT)}: undeclared Skill package entry"
                )

        scripts_dir = skill_dir / "scripts"
        if scripts_dir.is_dir():
            skill_text = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
            for script in sorted(path for path in scripts_dir.rglob("*") if path.is_file()):
                relative = script.relative_to(skill_dir).as_posix()
                if relative not in skill_text:
                    errors.append(
                        f"{script.relative_to(REPOSITORY_ROOT)}: Skill script is not routed "
                        "from SKILL.md"
                    )


def _skill_files(errors: list[str]) -> dict[str, Path]:
    files = {path.parent.name: path for path in SKILLS_ROOT.glob("*/SKILL.md")}
    missing = REQUIRED_SKILLS - set(files)
    if missing:
        errors.append(f"missing required production Skills: {sorted(missing)}")
    unexpected = set(files) - REQUIRED_SKILLS
    if unexpected:
        errors.append(f"unexpected production Skills: {sorted(unexpected)}")
    return files


def _mentions_tool(text: str, name: str) -> bool:
    """Whether `name` appears in `text` as a whole tool identifier."""
    # The plain substring test runs first: most files never mention most retired names, and
    # running the boundary regex for every (file, name) pair dominated this script's runtime.
    return name in text and bool(
        re.search(rf"(?<![A-Za-z0-9_]){re.escape(name)}(?![A-Za-z0-9_])", text)
    )


def _check_skills(
    errors: list[str],
    skill_files: dict[str, Path],
) -> None:
    for skill_name, path in sorted(skill_files.items()):
        text = path.read_text(encoding="utf-8")
        line_count = len(text.splitlines())
        if line_count > MAX_MAIN_SKILL_LINES:
            errors.append(
                f"{skill_name}/SKILL.md: {line_count} lines exceeds the "
                f"{MAX_MAIN_SKILL_LINES}-line progressive-disclosure limit"
            )
        if not text.startswith("---\n"):
            errors.append(f"{skill_name}/SKILL.md: missing YAML frontmatter")
        if f"name: {skill_name}\n" not in text[:1000]:
            errors.append(f"{skill_name}/SKILL.md: frontmatter name does not match directory")
        if "description:" not in text[:1000]:
            errors.append(f"{skill_name}/SKILL.md: missing frontmatter description")
        if "Use when" not in text[:1500] or "Do not use" not in text[:1500]:
            errors.append(
                f"{skill_name}/SKILL.md: description must state positive and negative triggers"
            )
        for marker in ROUTING_MARKERS.get(skill_name, ()):
            if marker not in text:
                errors.append(f"{skill_name}/SKILL.md: missing routing boundary {marker!r}")
        if any(pattern.search(text) for pattern in MANDATORY_VERSION_PROBE_PATTERNS):
            errors.append(
                f"{skill_name}/SKILL.md: version checks must remain explicit diagnostics, "
                "not a mandatory entry probe"
            )
        if "Use the user's language" not in text:
            errors.append(f"{skill_name}/SKILL.md: missing user-language output policy")

        agent_file = path.parent / "agents" / "openai.yaml"
        if not agent_file.is_file():
            errors.append(f"{skill_name}: missing agents/openai.yaml")
        else:
            agent_text = agent_file.read_text(encoding="utf-8")
            if f"${skill_name}" not in agent_text:
                errors.append(
                    f"{skill_name}/agents/openai.yaml: default prompt must name ${skill_name}"
                )
            if skill_name == "account-connection" and "dependencies:" in agent_text:
                errors.append("account-connection must load before MCP authentication")
            if skill_name != "account-connection" and 'value: "quandora"' not in agent_text:
                errors.append(
                    f"{skill_name}/agents/openai.yaml: missing Quandora MCP dependency"
                )
            for metadata_key in ("icon_small", "icon_large", "brand_color"):
                if f"  {metadata_key}:" not in agent_text:
                    errors.append(
                        f"{skill_name}/agents/openai.yaml: missing interface.{metadata_key}"
                    )
            for icon_path in re.findall(
                r'^\s+icon_(?:small|large):\s+"([^"]+)"$', agent_text, re.MULTILINE
            ):
                resolved_icon = (path.parent / icon_path).resolve()
                if not resolved_icon.is_file():
                    errors.append(
                        f"{skill_name}/agents/openai.yaml: icon does not exist: {icon_path!r}"
                    )

        for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
            if target.startswith(("http://", "https://", "#")):
                continue
            local_target = (path.parent / target.split("#", 1)[0]).resolve()
            if not local_target.exists():
                errors.append(f"{skill_name}/SKILL.md: broken local reference {target!r}")

        reference_dir = path.parent / "references"
        if reference_dir.is_dir():
            linked = {
                (path.parent / target.split("#", 1)[0]).resolve()
                for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text)
                if not target.startswith(("http://", "https://", "#"))
            }
            for reference in reference_dir.glob("*.md"):
                if reference.resolve() not in linked:
                    errors.append(
                        f"{skill_name}/references/{reference.name}: supporting material is not "
                        "linked from its primary SKILL.md"
                    )

        if skill_name in SEARCH_DISCOVERY_SKILLS:
            support_text = text
            reference_dir = path.parent / "references"
            if reference_dir.is_dir():
                support_text += "\n" + "\n".join(
                    reference.read_text(encoding="utf-8")
                    for reference in sorted(reference_dir.glob("*.md"))
                )
            for marker in ("`query`", "`filters`", "byte-for-byte"):
                if marker not in support_text:
                    errors.append(
                        f"{skill_name}: search/pagination guidance is missing {marker!r}"
                    )

    all_tools = [
        tool for owned_tools in CANONICAL_TOOL_OWNERS.values() for tool in owned_tools
    ]
    if len(all_tools) != len(set(all_tools)):
        errors.append("canonical tool ownership map contains duplicate primary owners")
    for owner, owned_tools in CANONICAL_TOOL_OWNERS.items():
        owner_path = skill_files.get(owner)
        if owner_path is None:
            continue
        owner_text = owner_path.read_text(encoding="utf-8")
        for tool in sorted(owned_tools):
            if f"`{tool}`" not in owner_text:
                errors.append(f"{owner}/SKILL.md: missing primary tool ownership for {tool}")

    for skill_name, path in sorted(skill_files.items()):
        text = path.read_text(encoding="utf-8")
        for retired in sorted(RETIRED_TOOL_NAMES):
            if retired == "qd_plugin_ver" and path == PLUGIN_ROOT / "references/plugin-update.md":
                continue
            if _mentions_tool(text, retired):
                errors.append(f"{skill_name}/SKILL.md: retired tool name remains: {retired}")

        support_text = text
        reference_dir = path.parent / "references"
        if reference_dir.is_dir():
            support_text += "\n" + "\n".join(
                reference.read_text(encoding="utf-8")
                for reference in sorted(reference_dir.glob("*.md"))
            )
        normalized_support_text = " ".join(support_text.split())
        for marker in INTRADAY_CONTRACT_MARKERS.get(skill_name, ()):
            if " ".join(marker.split()) not in normalized_support_text:
                errors.append(
                    f"{skill_name}: missing Binance intraday contract boundary {marker!r}"
                )

    portfolio_path = skill_files.get("portfolio-building")
    if portfolio_path is not None:
        portfolio_text = portfolio_path.read_text(encoding="utf-8")
        for marker in PORTFOLIO_RESULT_METRIC_MARKERS:
            if marker not in portfolio_text:
                errors.append(
                    "portfolio-building/SKILL.md: missing canonical Portfolio result metric "
                    f"{marker!r}"
                )
        for marker in PORTFOLIO_SOURCE_EVIDENCE_MARKERS:
            if marker not in portfolio_text:
                errors.append(
                    "portfolio-building/SKILL.md: missing source-evidence workflow marker "
                    f"{marker!r}"
                )
        normalized_portfolio_text = " ".join(portfolio_text.split())
        for marker in PORTFOLIO_WINDOW_GUIDANCE_MARKERS:
            if marker not in normalized_portfolio_text:
                errors.append(
                    "portfolio-building/SKILL.md: missing fixed-window boundary "
                    f"{marker!r}"
                )
        for marker in PORTFOLIO_EQUAL_WEIGHT_MARKERS:
            if marker not in normalized_portfolio_text:
                errors.append(
                    "portfolio-building/SKILL.md: missing equal-capital recommendation rule "
                    f"{marker!r}"
                )
        if "resolves the actual latest data endpoint" in normalized_portfolio_text:
            errors.append(
                "portfolio-building/SKILL.md: retired provider-watermark guidance remains"
            )

    strategy_path = skill_files.get("strategy-building")
    if strategy_path is not None:
        normalized_strategy_text = " ".join(strategy_path.read_text(encoding="utf-8").split())
        for marker in STRATEGY_EQUAL_WEIGHT_MARKERS:
            if marker not in normalized_strategy_text:
                errors.append(
                    "strategy-building/SKILL.md: missing equal-weight recommendation rule "
                    f"{marker!r}"
                )
        ordinary_workflow = strategy_path.parent / "references" / "ordinary-strategy-workflow.md"
        ordinary_text = " ".join(
            ordinary_workflow.read_text(encoding="utf-8").split()
        )
        for marker in STRATEGY_CALLER_BOUNDARY_GUIDANCE_MARKERS:
            if marker not in ordinary_text:
                errors.append(
                    "strategy-building ordinary workflow: missing caller-boundary marker "
                    f"{marker!r}"
                )
        for marker in STRATEGY_SERVER_VALUE_GUIDANCE_MARKERS:
            if marker in ordinary_text:
                errors.append(
                    "strategy-building ordinary workflow: server-managed value leaked into "
                    f"Agent guidance via {marker!r}"
                )
        for marker in STRATEGY_WINDOW_GUIDANCE_MARKERS:
            if marker not in ordinary_text:
                errors.append(
                    "strategy-building ordinary workflow: missing optional-window boundary "
                    f"{marker!r}"
                )
        if "Omit both `start_date` and `end_date`" in ordinary_text or "including when an older tool schema still exposes them" in ordinary_text:
            errors.append(
                "strategy-building ordinary workflow: retired fixed-only date guidance remains"
            )
        if "dates, cash, fee rates" in ordinary_text:
            errors.append(
                "strategy-building ordinary workflow: server-managed fields remain "
                "documented as caller fields"
            )

    paper_path = skill_files.get("portfolio-trading-analysis")
    if paper_path is not None:
        paper_text = " ".join(paper_path.read_text(encoding="utf-8").split())
        if (
            "Use each exact `source_strategy_run_id` with `get_paper_trade_source`"
            in paper_text
        ):
            errors.append(
                "portfolio-trading-analysis: Portfolio-local source selector is cross-wired into the "
                "ordinary canonical FM source tool"
            )
        for marker in (
            "`start_portfolio_trading_run`",
            "`portfolio.portfolio_id`",
            "`execution_enabled=false`",
            "`execution_status=not_configured`",
            "one-component Portfolio",
            "Internal command IDs are not public selectors.",
        ):
            if marker not in paper_text:
                errors.append(f"portfolio-trading-analysis: missing canonical Trading boundary {marker!r}")
        for retired in ("a Portfolio-local selector is not a canonical FM StrategyRun identifier",
                        "evaluation and Paper both inherit creation-time capital"):
            if retired in paper_text:
                errors.append(f"portfolio-trading-analysis: retired contract remains: {retired!r}")

        metrics_path = paper_path.parent / "references/account-run-metrics.md"
        required_metrics = (
            "Returns, PnL, drawdown and Sharpe",
            "Never derive an account return",
            "get_live_account_run_performance(account_id, run_id)",
            "get_portfolio_trading_run_performance(portfolio_trading_run_id)",
        )
        for path in (paper_path, metrics_path):
            text = " ".join(path.read_text(encoding="utf-8").split()) if path.is_file() else ""
            for marker in required_metrics:
                if marker not in text:
                    errors.append(f"{path.relative_to(REPOSITORY_ROOT)}: missing Run-only performance boundary {marker!r}")
        for path in (paper_path, metrics_path):
            text = " ".join(path.read_text(encoding="utf-8").split()) if path.is_file() else ""
            for marker in ("`account_equity_usdt`", "`account_metric_availability`",
                           "`list_simulation_accounts`", "`available_balance_usdt`", "`balance_readiness`",
                           "current account tools do not expose the field"):
                if marker not in text:
                    errors.append(f"{path.relative_to(REPOSITORY_ROOT)}: missing account balance tool guidance {marker!r}")
            if "for account equity and balances" in text or "available balance fields" in text:
                errors.append(f"{path.relative_to(REPOSITORY_ROOT)}: account performance promises balance fields")
        metrics_text = metrics_path.read_text(encoding="utf-8") if metrics_path.is_file() else ""
        for line in metrics_text.splitlines():
            if line.startswith("| Account valuation |") and re.search(r"balance|wallet", line, re.I):
                errors.append("account-run-metrics.md: account performance promises balance fields")
        for path in sorted(paper_path.parent.rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            if re.search(r"account_roi|account_equity_change_usdt|FIRST_RUN_ACCOUNT_EQUITY_CHANGE", text, re.I):
                errors.append(f"{path.relative_to(REPOSITORY_ROOT)}: retired account return guidance remains")



def _check_runtime_markdown(errors: list[str], skill_files: dict[str, Path]) -> None:
    references = sorted(SKILLS_ROOT.glob("*/references/*.md")) + sorted((PLUGIN_ROOT / "references").glob("*.md"))
    paths = [
        REPOSITORY_ROOT / "README.md",
        PLUGIN_ROOT / "README.md",
        *skill_files.values(),
        *references,
    ]
    for path in sorted(paths):
        text = path.read_text(encoding="utf-8")
        cjk_match = PUBLIC_PROSE_CJK.search(text)
        if cjk_match:
            line = text.count("\n", 0, cjk_match.start()) + 1
            errors.append(
                f"{path.relative_to(REPOSITORY_ROOT)}:{line}: public package prose "
                "must remain in consistent English"
            )
        for needle, meaning in FORBIDDEN_RUNTIME_MARKDOWN.items():
            if needle in text:
                errors.append(
                    f"{path.relative_to(REPOSITORY_ROOT)}: contains {meaning}: {needle!r}"
                )
        for retired in sorted(RETIRED_TOOL_NAMES):
            if retired == "qd_plugin_ver" and path == PLUGIN_ROOT / "references/plugin-update.md":
                continue
            if _mentions_tool(text, retired):
                errors.append(
                    f"{path.relative_to(REPOSITORY_ROOT)}: retired tool name remains: {retired}"
                )
        for kind in sorted(RETIRED_RESULT_BUNDLE_KINDS):
            if _mentions_tool(text, kind):
                errors.append(
                    f"{path.relative_to(REPOSITORY_ROOT)}: retired Result Bundle kind remains: {kind}"
                )

    for path, required_fragments in REQUIRED_RESULT_DESTINATIONS.items():
        text = path.read_text(encoding="utf-8")
        for fragment in required_fragments:
            if fragment not in text:
                errors.append(
                    f"{path.relative_to(REPOSITORY_ROOT)}: "
                    f"missing portable result-destination contract: {fragment!r}"
                )


SHARED_CONNECTION_POLICY = "../../references/connection-and-security.md"
SHARED_FAILED_MUTATIONS = "../../references/failed-mutations.md"
# The three cases use the gateway's field names and values (`error.details.mutation_outcome`,
# `error.details.confirm_with`); see "Failed mutations: committed or unknown" in the gateway docs.
FAILED_MUTATION_MARKERS = (
    "`error.details`",
    "`mutation_outcome`: `committed` or `unknown`",
    "The list in the error is the authority",
    "`mutation_outcome: committed`: do not repeat the call. Read with `confirm_with`",
    "`mutation_outcome: unknown`: read with `confirm_with` first. Only if the read shows no effect, "
    "repeat the identical call (same arguments) once, within ten minutes of the first attempt",
    "Neither field: the request was refused. Follow `retryable`",
    "cannot create a duplicate",
    "are safe to repeat",
    "No tool accepts an idempotency key",
)
# No tool takes an idempotency key from the agent, so no text may tell it to reuse or supply one.
AGENT_IDEMPOTENCY_KEY_PATTERN = re.compile(
    r"\b(?:reuse|reusing|supply|send|pass|persisted|original|new|same)\b[^.]{0,60}"
    r"\bidempotency (?:key|identity)",
    re.IGNORECASE,
)


NOTEBOOK_TOOLS = (
    "get_research_context",
    "list_research_notes",
    "get_research_note",
    "record_research_conclusion",
    "wait_for_runs",
)
NOTEBOOK_BOUNDARIES = (
    "never add a separate note call",
    "Write one note per decision",
    "A note grants no authority",
    "Never conclude on a non-terminal run",
    "Waiting never re-drives work",
    "which becomes the thread topic",
    "still ends with its conclusion",
)


def _check_research_notebook(errors: list[str], skill_files: dict[str, Path]) -> None:
    """Every research Skill shares one notebook policy that owns the notebook tools."""
    notebook = PLUGIN_ROOT / "references/research-notebook.md"
    if not notebook.is_file():
        errors.append("missing shared research notebook reference")
        return
    text = notebook.read_text(encoding="utf-8")
    for tool in NOTEBOOK_TOOLS:
        if f"`{tool}`" not in text:
            errors.append(f"references/research-notebook.md: missing notebook tool {tool}")
    normalized = " ".join(text.split())
    for marker in NOTEBOOK_BOUNDARIES:
        if marker not in normalized:
            errors.append(f"references/research-notebook.md: missing notebook boundary {marker!r}")
    for name, path in sorted(skill_files.items()):
        if name == "account-connection":
            continue
        if "](../../references/research-notebook.md)" not in path.read_text(encoding="utf-8"):
            errors.append(f"{name}: missing research notebook link")


# Factor mining and analysis are a complete job. Their files, and every reference they reach, describe
# that job only and state the period of their evidence instead of naming other periods.
FACTOR_SKILLS = ("factor-mining", "factor-analysis")
STRATEGY_SKILLS = ("strategy-building", "strategy-analysis")
FACTOR_CALL_ORDERS = "references/factor-call-orders.md"
STRATEGY_CALL_ORDER = "references/strategy-call-order.md"
FACTOR_JOB_FOREIGN_TEXT = {
    text: re.compile(rf"(?<![A-Za-z0-9_-]){re.escape(text)}(?![A-Za-z0-9_])", flags)
    for text, flags in (
        ("$strategy-building", 0),
        ("$strategy-analysis", 0),
        ("list_eligible_strategy_factors", 0),
        ("list_strategy_library_factors", 0),
        ("rank_similar_library_factors", 0),
        ("OOS", 0),
        ("out-of-sample", re.IGNORECASE),
        ("ALL-window", re.IGNORECASE),
        ("full-sample", re.IGNORECASE),
        ("internal windows", re.IGNORECASE),
    )
}
# A Strategy's members come from the strategy library. A Skill that names the Factor list as well
# sends the Agent there first, and Factor Mining refuses the Strategy built from it.
STRATEGY_JOB_FOREIGN_TOOLS = ("list_eligible_strategy_factors", "get_eligible_strategy_factor")
MARKDOWN_LINK = re.compile(r"\[[^\]]+\]\(([^)#\s]+)")


def _reachable_files(skill_names: tuple[str, ...]) -> list[Path]:
    """The text files of these Skills and every package document they link, at any depth."""
    pending = [
        path
        for name in skill_names
        for path in sorted((SKILLS_ROOT / name).rglob("*"))
        if path.suffix in {".md", ".yaml"}
    ]
    reached: dict[Path, None] = {}
    while pending:
        path = pending.pop()
        if path in reached:
            continue
        reached[path] = None
        if path.suffix != ".md":
            continue
        for target in MARKDOWN_LINK.findall(path.read_text(encoding="utf-8")):
            linked = (path.parent / target).resolve()
            if linked.suffix == ".md" and linked.is_file() and linked.is_relative_to(PLUGIN_ROOT):
                pending.append(linked)
    return sorted(reached)


def _check_job_boundaries(errors: list[str]) -> None:
    factor_files = _reachable_files(FACTOR_SKILLS)
    for path in factor_files:
        text = " ".join(path.read_text(encoding="utf-8").split())
        for name, pattern in FACTOR_JOB_FOREIGN_TEXT.items():
            if pattern.search(text):
                errors.append(
                    f"{path.relative_to(REPOSITORY_ROOT)}: a Factor Skill reaches this file, "
                    f"so it cannot contain {name!r}"
                )
    for path in _reachable_files(STRATEGY_SKILLS):
        text = path.read_text(encoding="utf-8")
        for name in STRATEGY_JOB_FOREIGN_TOOLS:
            if name in text:
                errors.append(
                    f"{path.relative_to(REPOSITORY_ROOT)}: a Strategy Skill reaches this file, "
                    f"so it cannot contain {name!r}"
                )
    for files, own, other, job in (
        (factor_files, FACTOR_CALL_ORDERS, STRATEGY_CALL_ORDER, "Factor"),
        (_reachable_files(STRATEGY_SKILLS), STRATEGY_CALL_ORDER, FACTOR_CALL_ORDERS, "Strategy"),
    ):
        if PLUGIN_ROOT / own not in files:
            errors.append(f"{job} Skills: missing link to {own}")
        if PLUGIN_ROOT / other in files:
            errors.append(f"{job} Skills: must not reach {other}")


def _check_research_workflows(errors: list[str], skill_files: dict[str, Path]) -> None:
    """Keep the executable prompt package's intent, evidence and access boundaries intact."""
    shared = PLUGIN_ROOT / "references/research-workflows.md"
    if not shared.is_file():
        errors.append("missing shared research intent/evidence contract")
        return
    for name, path in skill_files.items():
        if name == "account-connection":
            continue
        if "](../../references/research-workflows.md)" not in path.read_text(encoding="utf-8"):
            errors.append(f"{name}: missing shared research intent/evidence link")

    boundaries = {
        shared: (
            "Analysis-only is read-only",
            "For design-only requests, stop at the proposed definition",
            "Never silently change supplied",
            "A backtest over any historical period is still a backtest",
            "Shared child research remains in its returned access context",
            "No dedicated guaranteed public projection",
            "local runtime, ZIP, notebook or export",
        ),
        PLUGIN_ROOT / "references/portfolio-neutrality.md": (
            "Positive constant scaling does not change correlation",
            "Sleeve equity shares can drift",
            "Do not present initial-weight estimates as realized full-run risk contributions",
        ),
        SKILLS_ROOT / "portfolio-building/references/selection-and-weighting.md": (
            "one to five distinct exact Strategies",
            "one-component Portfolio remains valid",
            "Initial weights can drift",
            "authorized additional experiment",
        ),
        SKILLS_ROOT / "portfolio-analysis/SKILL.md": (
            "This is read-only backtest diagnosis",
            "components[].strategy_run_id",
            "Do not substitute a better or newer member run",
            "Historical evidence supports improvement",
            "Insufficient evidence",
            "unless the user asked for that exact operation",
        ),
        SKILLS_ROOT / "portfolio-analysis/references/evidence-contract.md": (
            "Without a supported same-window projection",
            "Clipped curves alone do not establish clipped fees or funding",
            "never fetch replacement prices",
        ),
        SKILLS_ROOT / "portfolio-trading-analysis/SKILL.md": (
            "For analysis-only requests, remain read-only",
            "## Real Live Is Read Only",
            "all other Live changes are frontend-only",
            "never create a replacement",
        ),
        SKILLS_ROOT / "portfolio-trading-analysis/references/forward-test-analysis.md": (
            "authoritative current net book",
            "Do not sum legacy member snapshots",
            "bounded recent records, not a full historical export",
            "Historical OOS remains a backtest",
            "separate validation segments",
            "does not authorize changing weights",
        ),
    }
    for path, markers in boundaries.items():
        if not path.is_file():
            errors.append(f"missing research workflow reference: {path.relative_to(REPOSITORY_ROOT)}")
            continue
        text = " ".join(path.read_text(encoding="utf-8").split())
        for marker in markers:
            if marker not in text:
                errors.append(f"{path.relative_to(REPOSITORY_ROOT)}: missing research boundary {marker!r}")

    # Supporting references and metadata must be migrated too, not just the primary SKILL files.
    for path in sorted(PLUGIN_ROOT.rglob("*")):
        if not path.is_file() or path.suffix not in {".md", ".yaml", ".json"}:
            continue
        text = path.read_text(encoding="utf-8")
        for retired in ("strategy-portfolio", "paper-trading"):
            if retired in text:
                errors.append(f"{path.relative_to(REPOSITORY_ROOT)}: retired Skill entry {retired!r}")
        for name in re.findall(r"\$([a-z]+(?:-[a-z]+)+)", text):
            if name not in skill_files:
                errors.append(f"{path.relative_to(REPOSITORY_ROOT)}: unknown Skill handoff ${name}")
        if path.suffix == ".md":
            for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
                if target.startswith(("https://", "http://", "#")):
                    continue
                if not (path.parent / target.split("#", 1)[0]).resolve().exists():
                    errors.append(f"{path.relative_to(REPOSITORY_ROOT)}: broken supporting reference {target!r}")


def _package_files(root: Path, excluded: frozenset[str] = frozenset()) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file() and path.relative_to(root).parts[0] not in excluded
    }


def _check_codex_package(errors: list[str]) -> None:
    label = "plugins/quandora-codex"
    if not CODEX_PACKAGE_ROOT.is_dir():
        errors.append(f"{label}: missing Codex package; run scripts/sync-codex-package.py")
        return
    for name in sorted(CODEX_EXCLUDED_ROOT_FILES):
        if (CODEX_PACKAGE_ROOT / name).exists():
            errors.append(
                f"{label}/{name}: Codex package must not carry Agent Plugins or Antigravity root "
                "files; Codex then binds only part of the MCP tools"
            )
    if any(path.is_symlink() for path in CODEX_PACKAGE_ROOT.rglob("*")):
        errors.append(f"{label}: symbolic links are not allowed")
    shared = _package_files(PLUGIN_ROOT, CODEX_EXCLUDED_ROOT_FILES)
    codex = _package_files(CODEX_PACKAGE_ROOT)
    drift = sorted(
        name for name in shared.keys() | codex.keys()
        if name not in CODEX_EXCLUDED_ROOT_FILES and shared.get(name) != codex.get(name)
    )
    if drift:
        errors.append(
            f"{label}: differs from plugins/quandora ({', '.join(drift[:5])}"
            f"{', ...' if len(drift) > 5 else ''}); run scripts/sync-codex-package.py"
        )
    marketplace = _load_json(CODEX_MARKETPLACE)
    paths = [
        plugin.get("source", {}).get("path")
        for plugin in marketplace.get("plugins", [])
        if plugin.get("name") == PRODUCTION_MCP_SERVER
    ]
    if paths != [CODEX_PACKAGE_PATH]:
        errors.append(
            f".agents/plugins/marketplace.json: Codex must install {CODEX_PACKAGE_PATH}, got {paths}"
        )


def _check_connection_policy(errors: list[str], skill_files: dict[str, Path]) -> None:
    policy = PLUGIN_ROOT / "references/connection-and-security.md"
    if not policy.is_file():
        errors.append("missing shared connection recovery policy")
        return
    for name, path in skill_files.items():
        if f"]({SHARED_CONNECTION_POLICY})" not in path.read_text(encoding="utf-8"):
            errors.append(f"{name}: missing shared connection recovery policy link")
    text = " ".join(policy.read_text(encoding="utf-8").split())
    for marker in (
        "automatic token refresh first", "retry an affected read once",
        "follow [Failed mutations](failed-mutations.md)",
        "Never create a replacement backtest or Trading run",
        "terminal authorization failure", "Respect cancellation and security denials",
        "Do not display token lifetimes", "same installed package",
        "A failed check is nonblocking", "without guessing",
        "Preserve explicit version pins", "existing update authorization",
        "Look each tool up by its exact name",
        "is not evidence that the tool is missing",
        "Never print full declarations for the whole catalog",
    ):
        if marker not in text.replace("**", ""):
            errors.append(f"shared connection policy: missing recovery boundary {marker!r}")
    failed_mutations = PLUGIN_ROOT / "references/failed-mutations.md"
    if not failed_mutations.is_file():
        errors.append("missing shared failed-mutation rule")
    else:
        rule_text = " ".join(failed_mutations.read_text(encoding="utf-8").split())
        for marker in FAILED_MUTATION_MARKERS:
            if marker not in rule_text:
                errors.append(f"shared failed-mutation rule: missing {marker!r}")
        for name, path in skill_files.items():
            if f"]({SHARED_FAILED_MUTATIONS})" not in path.read_text(encoding="utf-8"):
                errors.append(f"{name}: missing shared failed-mutation rule link")
    for path in [REPOSITORY_ROOT / "README.md", *PLUGIN_ROOT.rglob("*.md")]:
        if path == failed_mutations:
            continue
        if AGENT_IDEMPOTENCY_KEY_PATTERN.search(" ".join(path.read_text(encoding="utf-8").split())):
            errors.append(
                f"{path.relative_to(REPOSITORY_ROOT)}: tells the Agent to reuse or supply an "
                "idempotency key"
            )
    codex_recovery = PLUGIN_ROOT / "references/codex-authorization-recovery.md"
    if "](codex-authorization-recovery.md)" not in policy.read_text(encoding="utf-8"):
        errors.append("shared connection policy: missing Codex authorization recovery link")
    if not codex_recovery.is_file():
        errors.append("missing bundled Codex authorization recovery guide")
    else:
        recovery_text = " ".join(codex_recovery.read_text(encoding="utf-8").split())
        for marker in (
            "`plugin_not_found`", "not an authorization denial",
            "same desktop host and configuration context",
            "Do not assume a global `codex` executable shares the desktop configuration",
            "codex --version", "codex mcp get quandora --json", "codex mcp login --help",
            "enabled", "Streamable HTTP", "https://mcp.quandora.ai/quant",
            "codex mcp login quandora", "one foreground native OAuth flow",
            "Do not ask the user to paste a recovery prompt or run the command",
            "Respect a security denial; never try another execution path to bypass it",
            "Only the user approves additional access",
            "Do not repeat login when the callback succeeds but the grant remains unchanged",
            "`list_strategy_families`", "`list_strategies`", "`list_portfolio_families`",
            "`list_portfolios`", "Do not use a fixed tool count",
            "Do not create a Portfolio or submit a backtest as a recovery probe",
        ):
            if marker not in recovery_text:
                errors.append(f"Codex authorization recovery: missing boundary {marker!r}")
    guide = PLUGIN_ROOT / "references/plugin-update.md"
    if not guide.is_file():
        errors.append("missing bundled plugin update guide")
    else:
        guide_text = guide.read_text()
        for command in ("codex plugin marketplace upgrade quandora",
                        "codex plugin add quandora@quandora --json",
                        "claude plugin marketplace update quandora",
                        "claude plugin update quandora@quandora"):
            if command not in guide_text:
                errors.append("update guide missing host-managed refresh/update command")
    paths = [REPOSITORY_ROOT / "README.md", *PLUGIN_ROOT.rglob("*.md")]
    for path in paths:
        text = " ".join(path.read_text(encoding="utf-8").split())
        for phrase in RETIRED_WEIGHT_RECOMMENDATIONS:
            if phrase in text:
                errors.append(
                    f"{path.relative_to(REPOSITORY_ROOT)}: optimized-weight recommendation "
                    f"remains: {phrase!r}"
                )
        if re.search(r"(?:create_\w+_result_bundle_download|read_\w+_result_bundle_chunk)", text):
            errors.append(f"{path.relative_to(REPOSITORY_ROOT)}: use the unified Result Bundle export tool")
        for pattern, reason in (
            (r"update or reinstall", "premature reinstall guidance"),
            (r"(?:access )?token is valid for", "user-facing token lifetime boilerplate"),
            (r"Refresh the Quandora MCP connection", "user-facing refresh prompt"),
            (r"before every business call.*check_quandora_plugin_version",
             "repeated blocking version probe"),
        ):
            if re.search(pattern, text, re.IGNORECASE):
                errors.append(f"{path.relative_to(REPOSITORY_ROOT)}: {reason}")
        if path.name == "SKILL.md" or path == policy:
            if re.search(r"`\d+\.\d+(?:\.\d+)?-[\w.]+`", text) or any(
                re.search(r"(?:installed_version|plugin version|release label)", line, re.I)
                and re.search(r"`\d+\.\d+(?:\.\d+)?`", line)
                for line in path.read_text(encoding="utf-8").splitlines()
            ):
                errors.append(f"{path.relative_to(REPOSITORY_ROOT)}: hardcoded release label")


# Production Auth lists run_factor_version only behind REMOTE_MCP_RUN_FACTOR_VERSION_ENABLED;
# every action path that names it must say what to do when it is not listed.
RUN_FACTOR_VERSION_FALLBACK = "`run_factor_version` is not in the tool list"
RUN_FACTOR_VERSION_ACTION_PATHS = (
    SKILLS_ROOT / "factor-mining/SKILL.md",
    SKILLS_ROOT / "factor-mining/references/run-and-result-delivery.md",
    SKILLS_ROOT / "factor-analysis/references/diagnosis-and-experiments.md",
    PLUGIN_ROOT / "references/factor-call-orders.md",
)


def _git(*args: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(["git", *args], cwd=REPOSITORY_ROOT, capture_output=True, check=False)


def _check_workbuddy_script_commit(errors: list[str], guide: str) -> None:
    refs = set(WORKBUDDY_SCRIPT_REF.findall(guide))
    if len(refs) != 1 or not re.fullmatch(r"[0-9a-f]{40}", next(iter(refs))):
        errors.append(
            "WorkBuddy guide must name its scripts by one full commit SHA, not a branch: "
            + ", ".join(sorted(refs) or ["none"])
        )
        return
    commit = refs.pop()
    for handoff in WORKBUDDY_SCRIPT_BASE_HANDOFFS:
        if handoff not in guide:
            errors.append(f"WorkBuddy guide must pass its script commit to the bootstrap: {handoff}")
    try:
        known = _git("cat-file", "-e", f"{commit}^{{commit}}").returncode == 0
    except FileNotFoundError:
        errors.append("WorkBuddy script commit check needs git")
        return
    if not known:
        errors.append(
            f"WorkBuddy guide script commit {commit} is not in this clone; fetch the full history"
        )
        return
    if _git("merge-base", "--is-ancestor", commit, "HEAD").returncode != 0:
        errors.append(
            f"WorkBuddy guide script commit {commit} is not in HEAD's history; "
            "merge WorkBuddy script changes with a merge commit"
        )
    for bootstrap_name, installer_name, _ in WORKBUDDY_PLATFORM_SCRIPTS:
        for name in (bootstrap_name, installer_name):
            pinned = _git("show", f"{commit}:plugins/quandora/scripts/{name}")
            if pinned.returncode != 0 or pinned.stdout != (PLUGIN_ROOT / "scripts" / name).read_bytes():
                errors.append(
                    f"WorkBuddy guide script commit differs from the working tree: {name}; "
                    "commit the script change, then run scripts/pin-workbuddy-scripts.py"
                )


def _check_workbuddy_install_prompt(errors: list[str], guide: str) -> None:
    readme = (REPOSITORY_ROOT / "README.md").read_text(encoding="utf-8")
    prompts = [line for line in readme.splitlines() if WORKBUDDY_GUIDE_URL in line]
    handoffs = [line[2:] for line in guide.splitlines() if line.startswith("> ") and WORKBUDDY_GUIDE_URL in line]
    if len(prompts) != 1 or len(handoffs) != 1 or prompts != handoffs:
        errors.append("WorkBuddy install prompt must be the same single line in README.md and the guide's handoff")
    if not all(prompt.startswith(WORKBUDDY_PROMPT_OPENING) for prompt in prompts + handoffs):
        errors.append("WorkBuddy install prompt must have the Agent download the guide with curl instead of WebFetch")


def _check_production_delivery(errors: list[str]) -> None:
    expected_url = "https://mcp.quandora.ai/quant"
    for filename in (".mcp.json", "mcp.json"):
        document = _load_json(PLUGIN_ROOT / filename)
        servers = document.get("mcpServers", document)
        if set(servers) != {"quandora"}:
            errors.append(f"{filename}: production MCP identity mismatch")
        server = servers.get("quandora", {})
        if server.get("url") != expected_url or server.get("oauth_resource", expected_url) != expected_url:
            errors.append(f"{filename}: production MCP endpoint mismatch")
    kimi = _load_json(REPOSITORY_ROOT / "kimi.plugin.json")
    if kimi.get("mcpServers", {}).get("quandora", {}).get("url") != expected_url:
        errors.append("Kimi production MCP endpoint mismatch")
    for path in DIRECT_VERSION_MANIFESTS:
        if _load_json(path).get("name") != "quandora":
            errors.append(f"{path.name}: production plugin identity mismatch")
    for path in PLUGIN_ROOT.rglob("*"):
        if path.is_file() and path.suffix in {".md", ".yaml", ".json", ".sh", ".ps1", ".js"}:
            text = path.read_text(encoding="utf-8")
            if any(token in text for token in ("quandora-staging", "mcp-staging.", "quandora-plugins-staging")):
                errors.append(f"{path.relative_to(REPOSITORY_ROOT)}: staging identity leaked into production")
    scripts = PLUGIN_ROOT / "scripts"
    guide = WORKBUDDY_GUIDE.read_text(encoding="utf-8")
    _check_workbuddy_script_commit(errors, guide)
    _check_workbuddy_install_prompt(errors, guide)
    installers: dict[str, str] = {}
    for bootstrap_name, installer_name, pin in WORKBUDDY_PLATFORM_SCRIPTS:
        bootstrap = scripts / bootstrap_name
        digest = hashlib.sha256((scripts / installer_name).read_bytes()).hexdigest()
        if pin.format(digest) not in bootstrap.read_text(encoding="utf-8"):
            errors.append(f"WorkBuddy component integrity mismatch: {installer_name}")
        if hashlib.sha256(bootstrap.read_bytes()).hexdigest() not in guide:
            errors.append(f"WorkBuddy bootstrap guide integrity mismatch: {bootstrap_name}")
        installers[installer_name] = (scripts / installer_name).read_text(encoding="utf-8")
    for installer_name, installer in installers.items():
        declared = re.search(r"const EXPECTED_SKILLS = (\[.*?\]);", installer, re.DOTALL)
        if not declared or set(re.findall(r'"([^"\n]+)"', declared.group(1))) != REQUIRED_SKILLS:
            errors.append(f"WorkBuddy expected Skill set differs from package: {installer_name}")
    # macOS reads the bundle identifier from Info.plist; Windows reads the same identifier
    # from WorkBuddy's bundled CLI product file. Both must accept exactly the same editions.
    source = (scripts / "workbuddy-cn-bootstrap-macos.sh").read_text(encoding="utf-8")
    listed = re.search(r"^readonly SUPPORTED_BUNDLE_IDS='([^']*)'$", source, re.MULTILINE)
    cased = re.search(r"^\s*([a-z0-9.|-]+)\) return 0 ;;$", source, re.MULTILINE)
    bootstrap_ids = set(listed.group(1).split()) if listed else set()
    if not bootstrap_ids or not cased or set(cased.group(1).split("|")) != bootstrap_ids:
        errors.append("WorkBuddy supported editions differ between bootstrap and installer")
    for installer_name, installer in installers.items():
        editions = re.search(r"const SUPPORTED_EDITIONS = new Map\(\[(.*?)\]\);", installer, re.DOTALL)
        if not editions or set(re.findall(r'\["([^"]+)",', editions.group(1))) != bootstrap_ids:
            errors.append(f"WorkBuddy supported editions differ between bootstrap and installer: {installer_name}")
    # WorkBuddy's Agent shell, on macOS and Windows, inherits CODEBUDDY_DISABLE_PLUGIN_INSTALLS=1
    # from its Agent harness; a plugin manager started with it installs nothing and still exits 0.
    for installer_name, installer in installers.items():
        runtime_keys = re.search(r"const AGENT_RUNTIME_ENV_KEYS = (\[.*?\]);", installer, re.DOTALL)
        if not runtime_keys or '"CODEBUDDY_DISABLE_PLUGIN_INSTALLS"' not in runtime_keys.group(1):
            errors.append(
                f"WorkBuddy installer must clear the Agent harness plugin-install switch: {installer_name}"
            )
    for text in (*installers.values(), guide):
        if "get_factor_mining_status" not in text:
            errors.append("WorkBuddy protected probe must use canonical status tool")
    # WorkBuddy owns authorization; its application modules are private and change between
    # releases (5.11.3 removed the ones an earlier OAuth helper loaded).
    for path in sorted(scripts.glob("workbuddy-*.js")):
        modules = re.findall(r"\b(?:require|import)\(\s*([^)]*?)\s*\)", path.read_text(encoding="utf-8"))
        if any(not re.fullmatch(r'"node:[a-z_/]+"', module) for module in modules):
            errors.append(f"{path.name}: WorkBuddy installer may load only Node built-in modules")
    for path in RUN_FACTOR_VERSION_ACTION_PATHS:
        if RUN_FACTOR_VERSION_FALLBACK not in " ".join(path.read_text(encoding="utf-8").split()):
            errors.append(
                f"{path.relative_to(REPOSITORY_ROOT)}: missing production fallback for an "
                "unlisted run_factor_version"
            )


def main() -> int:
    errors: list[str] = []
    try:
        package_version = _check_manifests(errors)
        _check_production_delivery(errors)
        _check_package_shape(errors)
        _check_antigravity_manifest(errors)
        _check_agent_plugins_package(errors)
        skills = _skill_files(errors)
        _check_skills(errors, skills)
        _check_runtime_markdown(errors, skills)
        _check_connection_policy(errors, skills)
        _check_research_workflows(errors, skills)
        _check_job_boundaries(errors)
        _check_research_notebook(errors, skills)
        _check_codex_package(errors)
    except ValueError as exc:
        errors.append(str(exc))

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print(f"Quandora package checks passed for version {package_version}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
