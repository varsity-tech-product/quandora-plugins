"""Exercise package, research-routing and connection boundaries in disposable copies."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
# Package copies leave out .git; the WorkBuddy script-commit check reads this clone's history instead.
GIT_ENV = {
    **os.environ,
    "GIT_DIR": subprocess.run(
        ["git", "rev-parse", "--absolute-git-dir"], cwd=ROOT, text=True, capture_output=True, check=True
    ).stdout.strip(),
}


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, text=True, capture_output=True, check=True).stdout.strip()


class ConnectionPolicyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "package"
        shutil.copytree(ROOT, self.root, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        self.plugin = self.root / "plugins/quandora"
        self.policy = self.plugin / "references/connection-and-security.md"
        self.skill = self.plugin / "skills/portfolio-trading-analysis/SKILL.md"

    def check(self):
        result = subprocess.run(
            [sys.executable, str(self.root / "scripts/check-production-plugin.py")],
            text=True, capture_output=True, env=GIT_ENV,
        )
        return result.returncode, result.stdout + result.stderr

    def sync_codex_package(self):
        subprocess.run([sys.executable, str(self.root / "scripts/sync-codex-package.py")],
                       check=True, capture_output=True)

    def append(self, path, text):
        path.write_text(path.read_text() + "\n" + text + "\n")

    def rejected(self, expected):
        code, output = self.check()
        self.assertNotEqual(code, 0)
        self.assertIn(expected, output)

    def test_shipped_package(self):
        code, output = self.check()
        self.assertEqual(code, 0, output)

    def test_run_only_performance_boundaries_are_required(self):
        for relative in ("SKILL.md", "references/account-run-metrics.md"):
            path = self.skill.parent / relative
            original = path.read_text()
            for marker in ("Returns, PnL, drawdown and Sharpe", "Never derive an account return",
                           "get_live_account_run_performance(account_id, run_id)",
                           "get_portfolio_trading_run_performance(portfolio_trading_run_id)"):
                with self.subTest(file=relative, marker=marker):
                    path.write_text(original.replace(marker, "Removed performance boundary"))
                    self.rejected("missing Run-only performance boundary")
                    path.write_text(original)

    def test_account_balance_tool_guidance_is_required(self):
        for relative in ("SKILL.md", "references/account-run-metrics.md"):
            path = self.skill.parent / relative
            original = path.read_text()
            for marker in ("`account_equity_usdt`", "`account_metric_availability`",
                           "`list_simulation_accounts`", "`available_balance_usdt`", "`balance_readiness`",
                           "current account tools do not expose the field"):
                with self.subTest(file=relative, marker=marker):
                    path.write_text(original.replace(marker, "Removed balance guidance"))
                    self.rejected("missing account balance tool guidance")
                    path.write_text(original)

    def test_account_performance_balance_promises_are_rejected(self):
        metrics = self.skill.parent / "references/account-run-metrics.md"
        original = metrics.read_text()
        for field in ("available balance fields", "`available_balance_usdt`", "wallet balance"):
            with self.subTest(field=field):
                metrics.write_text(original.replace(
                    "`account_equity_usdt`, `account_metric_availability`",
                    f"`account_equity_usdt`, {field}, `account_metric_availability`",
                ))
                self.rejected("account performance promises balance fields")
                metrics.write_text(original)
        self.append(self.skill, "Use account performance for account equity and balances.")
        self.rejected("account performance promises balance fields")

    def test_retired_account_returns_are_rejected_in_skill_references(self):
        for relative in ("SKILL.md", "references/account-run-metrics.md", "references/forward-test-analysis.md"):
            path = self.skill.parent / relative
            original = path.read_text()
            for field in ("account_roi", "account_equity_change_usdt", "account_roi_baseline_equity_usdt", "FIRST_RUN_ACCOUNT_EQUITY_CHANGE"):
                with self.subTest(file=relative, field=field):
                    self.append(path, f"Report `{field}` as the account return.")
                    self.rejected("retired account return guidance remains")
                    path.write_text(original)

    def test_strategy_optional_window_boundaries_are_required(self):
        workflow = self.plugin / "skills/strategy-building/references/ordinary-strategy-workflow.md"
        original = workflow.read_text()
        for boundary in (
            "Optional `start_date` and\n`end_date`",
            "Preserve explicit dates unchanged",
            "dates belong to the Run, not the\nStrategy definition",
            "Omitted dates default to `2022-01-01` through the last complete UTC month end",
            "do not silently submit a different period",
            "Do not remove rejected dates and resubmit unless the user accepts",
            "A changed period requires a new request identity",
            "even across UTC month boundaries",
            "Preserve historical Run dates as returned",
        ):
            with self.subTest(boundary=boundary):
                self.assertIn(boundary, original)
                workflow.write_text(original.replace(boundary, "Removed date boundary"))
                self.rejected("missing optional-window boundary")
                workflow.write_text(original)

    def test_equal_weight_recommendation_rules_are_required(self):
        for relative, expected in (
            ("skills/strategy-building/SKILL.md", "missing equal-weight recommendation rule"),
            ("skills/portfolio-building/SKILL.md", "missing equal-capital recommendation rule"),
        ):
            with self.subTest(skill=relative):
                skill = self.plugin / relative
                original = skill.read_text()
                marker = "Every Strategy you" if "strategy" in relative else "Every Portfolio you"
                self.assertIn(marker, original)
                skill.write_text(original.replace(marker, "Each design you"))
                self.rejected(expected)
                skill.write_text(original)

    def test_optimized_weight_recommendation_is_rejected(self):
        reference = self.plugin / "skills/portfolio-building/references/selection-and-weighting.md"
        self.append(
            reference,
            "Inverse volatility or risk balance are research candidates to compare with equal capital.",
        )
        self.rejected("optimized-weight recommendation remains")

    def test_strategy_fixed_only_date_guidance_is_rejected(self):
        workflow = self.plugin / "skills/strategy-building/references/ordinary-strategy-workflow.md"
        self.append(workflow, "Omit both `start_date` and `end_date`, including when an older tool schema still exposes them.")
        self.rejected("retired fixed-only date guidance remains")

    def test_portfolio_fixed_window_boundaries_are_required(self):
        skill = self.plugin / "skills/portfolio-building/SKILL.md"
        original = skill.read_text()
        for boundary in (
            "`2022-01-01` through the last complete UTC month end",
            "or from `2024-01-01` on `hyperliquid`",
            "frozen at first acceptance",
            "recovery retain that accepted cutoff even when the month changes",
            "Leave dates omitted",
            "do not insert a remembered month-end or pre-submit component Runs locally",
            "Preserve historical Run dates as\nreturned",
            "never shorten the interval or report a result as ready without\nsufficient evidence",
        ):
            with self.subTest(boundary=boundary):
                self.assertIn(boundary, original)
                skill.write_text(original.replace(boundary, "Removed date boundary"))
                self.rejected("portfolio-building/SKILL.md: missing fixed-window boundary")
                skill.write_text(original)

    def test_portfolio_provider_watermark_guidance_is_rejected(self):
        self.append(self.plugin / "skills/portfolio-building/SKILL.md",
                    "FM resolves the actual latest data endpoint before accepting the Run.")
        self.rejected("retired provider-watermark guidance remains")

    def test_research_skill_must_link_the_notebook(self):
        skill = self.plugin / "skills/strategy-analysis/SKILL.md"
        skill.write_text(skill.read_text().replace("](../../references/research-notebook.md)", "](#)"))
        self.rejected("strategy-analysis: missing research notebook link")

    def test_notebook_reference_owns_its_tools_and_boundaries(self):
        notebook = self.plugin / "references/research-notebook.md"
        text = notebook.read_text().replace("`wait_for_runs`", "waiting")
        notebook.write_text(text.replace("Never conclude on a non-terminal run", "Conclude"))
        self.rejected("missing notebook tool wait_for_runs")
        self.rejected("missing notebook boundary 'Never conclude on a non-terminal run'")

    def test_old_bundle_fallback_is_not_taught_in_references(self):
        self.append(self.policy, "Use `read_strategy_result_bundle_chunk` after HTTP fails.")
        self.rejected("unified Result Bundle export tool")

    def test_account_and_seven_research_and_trading_entry_points(self):
        self.assertEqual(
            {p.parent.name for p in (self.plugin / "skills").glob("*/SKILL.md")},
            {"account-connection", "factor-mining", "factor-analysis", "strategy-building", "strategy-analysis",
             "portfolio-building", "portfolio-analysis", "portfolio-trading-analysis"},
        )

    def test_account_skill_cannot_require_authentication_to_load(self):
        self.append(
            self.plugin / "skills/account-connection/agents/openai.yaml",
            'dependencies:\n  tools:\n    - type: "mcp"\n      value: "quandora"',
        )
        self.rejected("account-connection must load before MCP authentication")

    def test_problem_report_keeps_consent_and_secret_boundaries(self):
        skill = self.plugin / "skills/account-connection/SKILL.md"
        original = skill.read_text()
        for boundary in ("Never file a report on your own", "Never include credentials",
                         "never guess one", "do not retry in a loop"):
            with self.subTest(boundary=boundary):
                skill.write_text(original.replace(boundary, "Removed report boundary"))
                self.rejected("account-connection/SKILL.md: missing routing boundary")
                skill.write_text(original)

    def test_problem_report_tool_has_one_owner(self):
        skill = self.plugin / "skills/account-connection/SKILL.md"
        skill.write_text(skill.read_text().replace("`submit_feedback_report`", "the report tool"))
        self.rejected("missing primary tool ownership for submit_feedback_report")

    def test_missing_portfolio_analysis(self):
        (self.plugin / "skills/portfolio-analysis/SKILL.md").unlink()
        self.rejected("missing required production Skills")

    def test_retired_handoff_in_supporting_reference(self):
        self.append(self.plugin / "references/research-workflows.md", "Use $strategy-portfolio.")
        self.rejected("retired Skill entry")

    def test_unknown_handoff(self):
        self.append(self.skill, "Use $portfolio-optimizer for the next step.")
        self.rejected("unknown Skill handoff")

    def test_missing_shared_research_contract(self):
        (self.plugin / "references/research-workflows.md").unlink()
        self.rejected("missing shared research intent/evidence contract")

    def test_each_research_skill_routes_to_research_contract(self):
        for skill in (self.plugin / "skills").glob("*/SKILL.md"):
            if skill.parent.name == "account-connection":
                continue
            with self.subTest(skill=skill.parent.name):
                original = skill.read_text()
                skill.write_text(original.replace("../../references/research-workflows.md", "../../README.md"))
                self.rejected("missing shared research intent/evidence link")
                skill.write_text(original)

    def test_broken_link_in_nested_research_reference(self):
        self.append(
            self.plugin / "skills/portfolio-building/references/selection-and-weighting.md",
            "[Logic card](../../portfolio-analysis/references/missing-card.md)",
        )
        self.rejected("broken supporting reference")

    def test_factor_skills_and_their_references_stay_with_the_factor_job(self):
        words = ("$strategy-building", "$strategy-analysis", "`list_eligible_strategy_factors`", "OOS",
                 "`list_strategy_library_factors`",
                 "Out-of-sample", "ALL-window", "full-sample", "internal\nwindows")
        for relative in ("skills/factor-mining/SKILL.md", "skills/factor-analysis/agents/openai.yaml",
                         "references/similarity-reference-values.md", "references/object-discovery.md"):
            path = self.plugin / relative
            original = path.read_text()
            self.append(path, "\n".join(f"# {word}" for word in words))
            code, output = self.check()
            path.write_text(original)
            self.assertNotEqual(code, 0)
            for name in ("$strategy-building", "$strategy-analysis", "list_eligible_strategy_factors",
                         "list_strategy_library_factors", "OOS", "out-of-sample", "ALL-window",
                         "full-sample", "internal windows"):
                with self.subTest(file=relative, word=name):
                    self.assertIn(f"{relative}: a Factor Skill reaches this file, "
                                  f"so it cannot contain {name!r}", output)

    def test_strategy_skills_name_one_source_of_members(self):
        for relative in ("skills/strategy-building/SKILL.md", "references/strategy-call-order.md",
                         "skills/strategy-analysis/references/artifacts-and-metrics.md"):
            for tool in ("list_eligible_strategy_factors", "get_eligible_strategy_factor"):
                with self.subTest(file=relative, tool=tool):
                    path = self.plugin / relative
                    original = path.read_text()
                    self.append(path, f"Call `{tool}`.")
                    self.rejected("a Strategy Skill reaches this file, "
                                  f"so it cannot contain {tool!r}")
                    path.write_text(original)

    def test_foreign_words_match_whole_words_outside_the_factor_job(self):
        self.append(self.plugin / "references/factor-call-orders.md", "Choose one Factor; do not loosen it.")
        self.append(self.plugin / "references/strategy-call-order.md", "Historical OOS is a backtest.")
        self.sync_codex_package()
        code, output = self.check()
        self.assertEqual(code, 0, output)

    def test_call_orders_stay_with_their_job(self):
        shared = self.plugin / "references/similarity-reference-values.md"
        original = shared.read_text()
        for target, job in (("strategy-call-order.md", "Factor"), ("factor-call-orders.md", "Strategy")):
            with self.subTest(target=target):
                self.append(shared, f"See [the order]({target}).")
                self.rejected(f"{job} Skills: must not reach references/{target}")
                shared.write_text(original)

    def test_lost_research_and_forward_boundaries(self):
        cases = (
            ("references/research-workflows.md", "For design-only requests, stop at the proposed definition"),
            ("references/research-workflows.md", "A backtest over any\nhistorical period is still a backtest"),
            ("references/portfolio-neutrality.md", "Positive constant scaling does not change correlation"),
            ("skills/portfolio-building/references/selection-and-weighting.md", "one-component Portfolio remains valid"),
            ("skills/portfolio-analysis/SKILL.md", "This is read-only backtest diagnosis"),
            ("skills/portfolio-analysis/SKILL.md", "components[].strategy_run_id"),
            ("skills/portfolio-analysis/references/evidence-contract.md", "Without a supported same-window projection"),
            ("skills/portfolio-trading-analysis/SKILL.md", "For analysis-only requests, remain read-only"),
            ("skills/portfolio-trading-analysis/references/forward-test-analysis.md", "Do not\nsum legacy member snapshots"),
            ("skills/portfolio-trading-analysis/references/forward-test-analysis.md", "bounded recent records, not a full\nhistorical export"),
        )
        for relative, boundary in cases:
            with self.subTest(boundary=boundary):
                path = self.plugin / relative
                original = path.read_text()
                self.assertIn(boundary, original)
                path.write_text(original.replace(boundary, "Removed boundary"))
                self.rejected("missing research boundary")
                path.write_text(original)

    def test_live_write_in_forward_reference_is_rejected(self):
        self.append(self.plugin / "skills/portfolio-trading-analysis/references/forward-test-analysis.md",
                    "Call `start_live_portfolio_run` after analyzing losses.")
        self.rejected("retired tool name remains")

    def test_retired_shared_factor_tools_are_rejected(self):
        for tool in ("list_shared_strategy_factor_candidates", "admit_shared_strategy_factor"):
            for relative in ("SKILL.md", "references/ordinary-strategy-workflow.md"):
                with self.subTest(tool=tool, file=relative):
                    path = self.plugin / "skills/strategy-building" / relative
                    original = path.read_text()
                    self.append(path, f"Call `{tool}` to select a shared Factor.")
                    self.rejected(f"retired tool name remains: {tool}")
                    path.write_text(original)

    def test_retired_share_bundle_kind_is_rejected(self):
        for relative in ("references/result-bundle-download.md",
                         "skills/portfolio-building/references/community-and-sharing.md"):
            with self.subTest(file=relative):
                path = self.plugin / relative
                original = path.read_text()
                self.append(path, 'Call `download_result_bundle` with `kind: "portfolio_share"`.')
                self.rejected("retired Result Bundle kind remains: portfolio_share")
                path.write_text(original)

    def test_backtest_driven_automatic_paper_claim_is_rejected(self):
        for relative in ("skills/portfolio-building/SKILL.md", "skills/strategy-building/SKILL.md"):
            with self.subTest(file=relative):
                path = self.plugin / relative
                original = path.read_text()
                self.append(path, "PB automatically provisions Paper after the Portfolio backtest.")
                self.rejected("backtest-driven automatic Paper claim")
                path.write_text(original)

    def test_required_management_tools_stay_with_their_owner(self):
        cases = (
            ("portfolio-building", "share_portfolio_with_user"),
            ("portfolio-trading-analysis", "pause_portfolio_trading_run"),
            ("portfolio-trading-analysis", "rename_simulation_account"),
            ("portfolio-analysis", "get_portfolio_backtest_result"),
            ("factor-mining", "run_factor_version"),
        )
        for name, tool in cases:
            with self.subTest(owner=name, tool=tool):
                path = self.plugin / f"skills/{name}/SKILL.md"
                original = path.read_text()
                path.write_text(original.replace(f"`{tool}`", "unrouted operation"))
                self.rejected(f"missing primary tool ownership for {tool}")
                path.write_text(original)

    def test_metadata_exposes_portfolio_analysis(self):
        path = self.plugin / ".codex-plugin/plugin.json"
        path.write_text(path.read_text().replace("Portfolio Analysis", "Portfolio Review"))
        self.rejected("metadata omits Portfolio Analysis")

    def test_codex_package_mirrors_the_shared_package(self):
        codex = self.root / "plugins/quandora-codex"
        self.append(self.policy, "An edit that was not synced.")
        self.rejected("differs from plugins/quandora")
        self.sync_codex_package()
        self.assertEqual(self.check()[0], 0)
        (codex / "plugin.json").write_text((self.plugin / "plugin.json").read_text())
        self.rejected("Codex package must not carry Agent Plugins or Antigravity root files")

    def test_codex_marketplace_installs_the_mirror(self):
        path = self.root / ".agents/plugins/marketplace.json"
        path.write_text(path.read_text().replace("./plugins/quandora-codex", "./plugins/quandora"))
        self.rejected("Codex must install ./plugins/quandora-codex")

    def test_missing_shared_policy(self):
        self.policy.unlink()
        self.rejected("missing shared connection recovery policy")

    def test_codex_recovery_guide_is_bundled_and_routed(self):
        guide = self.plugin / "references/codex-authorization-recovery.md"
        self.assertTrue(guide.is_file())
        original = self.policy.read_text()
        self.policy.write_text(original.replace(
            "](codex-authorization-recovery.md)", "](plugin-update.md)"))
        self.rejected("missing Codex authorization recovery link")
        self.policy.write_text(original)
        guide.unlink()
        self.rejected("missing bundled Codex authorization recovery guide")

    def test_codex_recovery_preserves_capability_and_consent_boundaries(self):
        guide = self.plugin / "references/codex-authorization-recovery.md"
        cases = (
            "`plugin_not_found`",
            "same desktop host and configuration context",
            "Do not assume a global `codex` executable shares the desktop configuration",
            "codex mcp get quandora --json",
            "https://mcp.quandora.ai/quant",
            "codex mcp login quandora",
            "one foreground native OAuth flow",
            "Do not ask the user to paste a recovery prompt or run the command",
            "Respect a security denial; never try another execution path to bypass it",
            "Only the user approves additional access",
            "Do not repeat login when the callback succeeds but the grant remains unchanged",
            "Do not use a fixed tool count",
            "Do not create a Portfolio or submit a backtest as a recovery probe",
        )
        original = guide.read_text()
        for boundary in cases:
            with self.subTest(boundary=boundary):
                self.assertIn(boundary, original)
                guide.write_text(original.replace(boundary, "Removed recovery boundary"))
                self.rejected("Codex authorization recovery: missing boundary")
                guide.write_text(original)

    def test_each_skill_routes_to_shared_policy(self):
        for skill in (self.plugin / "skills").glob("*/SKILL.md"):
            with self.subTest(skill=skill.parent.name):
                original = skill.read_text()
                skill.write_text(original.replace("../../references/connection-and-security.md", "../../README.md"))
                self.rejected("missing shared connection recovery policy link")
                skill.write_text(original)

    def test_reinstall_first_in_readme(self):
        self.append(self.root / "README.md", "If tools are missing, update or reinstall the plugin.")
        self.rejected("premature reinstall guidance")

    def test_token_lifetime_in_supporting_reference(self):
        self.append(self.policy, "A Quandora MCP access token is valid for 7 days.")
        self.rejected("user-facing token lifetime boilerplate")

    def test_refresh_prompt(self):
        self.append(self.skill, "Refresh the Quandora MCP connection.")
        self.rejected("user-facing refresh prompt")

    def test_hardcoded_version(self):
        self.append(self.skill, "Pass `2.5` as `installed_version`.")
        self.rejected("hardcoded release label")

    def test_mandatory_probe_in_shared_policy(self):
        self.append(self.policy, "Before every business call run `check_quandora_plugin_version`.")
        self.rejected("repeated blocking version probe")

    def test_update_guide_ships_inside_plugin(self):
        (self.plugin / "references/plugin-update.md").unlink()
        self.rejected("missing bundled plugin update guide")

    def test_marketplace_refresh_cannot_be_skipped(self):
        guide = self.plugin / "references/plugin-update.md"
        guide.write_text(guide.read_text().replace("codex plugin marketplace upgrade quandora", "skip refresh"))
        self.rejected("host-managed refresh/update command")

    def test_exact_name_tool_lookup_is_required(self):
        original = self.policy.read_text()
        for marker in ("Look each tool up by its exact name",
                       "is not evidence that the tool is missing",
                       "Never print full declarations for the whole catalog"):
            with self.subTest(marker=marker):
                self.policy.write_text(original.replace(marker, "Removed lookup rule"))
                self.rejected("missing recovery boundary")
                self.policy.write_text(original)

    def test_unsafe_mutation_recovery(self):
        self.policy.write_text(self.policy.read_text().replace(
            "follow [Failed mutations](failed-mutations.md)", "retry it"))
        self.rejected("missing recovery boundary")

    def test_missing_failed_mutation_rule(self):
        (self.plugin / "references/failed-mutations.md").unlink()
        self.rejected("missing shared failed-mutation rule")

    def test_failed_mutation_cases_are_required(self):
        rule = self.plugin / "references/failed-mutations.md"
        original = rule.read_text()
        for case in (
            "`mutation_outcome: committed`: do not repeat the call",
            "Only if the read shows no effect",
            "within ten minutes of the first attempt",
            "Neither field: the request was refused",
            "The list in the\n  error is the authority",
        ):
            with self.subTest(case=case):
                self.assertIn(case, original)
                rule.write_text(original.replace(case, "Removed case"))
                self.rejected("shared failed-mutation rule: missing")
                rule.write_text(original)

    def test_each_skill_routes_to_failed_mutation_rule(self):
        for skill in (self.plugin / "skills").glob("*/SKILL.md"):
            with self.subTest(skill=skill.parent.name):
                original = skill.read_text()
                skill.write_text(original.replace("../../references/failed-mutations.md", "../../README.md"))
                self.rejected("missing shared failed-mutation rule link")
                skill.write_text(original)

    def test_agent_supplied_idempotency_key(self):
        self.append(self.policy, "After a lost response, reuse the original idempotency key.")
        self.rejected("idempotency key")

    def test_manifest_skew(self):
        path = self.plugin / ".codex-plugin/plugin.json"
        data = json.loads(path.read_text()); data["version"] = "wrong-release"
        path.write_text(json.dumps(data))
        self.rejected("version")

    def test_antigravity_manifest_version_skew(self):
        path = self.plugin / "plugin.json"
        data = json.loads(path.read_text()); data["version"] = "wrong-release"
        path.write_text(json.dumps(data))
        self.rejected("Plugin version drift")

    def test_antigravity_manifest_rejects_unknown_keys(self):
        path = self.plugin / "plugin.json"
        data = json.loads(path.read_text()); data["mcpServers"] = "./mcp.json"
        path.write_text(json.dumps(data))
        self.rejected("unsupported Antigravity manifest keys")

    def test_antigravity_mcp_must_target_production(self):
        path = self.plugin / "mcp_config.json"
        data = json.loads(path.read_text())
        data["mcpServers"]["quandora"]["url"] = "https://mcp-staging.varsity.lol/quant"
        path.write_text(json.dumps(data))
        self.rejected("must use https://mcp.quandora.ai/quant")

    def test_antigravity_mcp_rejects_unsupported_server_keys(self):
        path = self.plugin / "mcp_config.json"
        data = json.loads(path.read_text())
        data["mcpServers"]["quandora"]["type"] = "http"
        path.write_text(json.dumps(data))
        self.rejected("unsupported Antigravity MCP server keys")

    def test_root_manifest_needs_agent_plugins_schema(self):
        path = self.plugin / "plugin.json"
        data = json.loads(path.read_text()); del data["$schema"]
        path.write_text(json.dumps(data))
        self.rejected("plugin-root manifest must declare the Agent Plugins $schema")

    def test_agent_plugins_mcp_rejects_legacy_transport(self):
        path = self.plugin / "mcp.json"
        data = json.loads(path.read_text())
        data["mcpServers"]["quandora"]["type"] = "http"
        path.write_text(json.dumps(data))
        self.rejected("must be a streamable-http server")

    def test_agent_plugins_mcp_requires_schema(self):
        path = self.plugin / "mcp.json"
        data = json.loads(path.read_text()); del data["$schema"]
        path.write_text(json.dumps(data))
        self.rejected("must be an Agent Plugins mcp.json")

    def test_cursor_and_codebuddy_declare_mcp_inline(self):
        for name in (".cursor-plugin", ".codebuddy-plugin"):
            with self.subTest(manifest=name):
                path = self.plugin / name / "plugin.json"
                original = path.read_text()
                data = json.loads(original); data["mcpServers"] = "./mcp.json"
                path.write_text(json.dumps(data))
                self.rejected("declare the quandora MCP server inline")
                path.write_text(original)

    def test_future_version_needs_no_instruction_change(self):
        paths = [self.root / "kimi.plugin.json", *self.root.glob(".*-plugin/marketplace.json"),
                 *self.plugin.glob(".*-plugin/plugin.json"), self.plugin / "plugin.json"]
        for path in paths:
            data = json.loads(path.read_text())
            if "version" in data:
                data["version"] = "future-release+canary"
            for plugin in data.get("plugins", []):
                if "version" in plugin:
                    plugin["version"] = "future-release+canary"
            path.write_text(json.dumps(data))
        self.sync_codex_package()
        code, output = self.check()
        self.assertEqual(code, 0, output)



    def test_staging_endpoint_is_rejected(self):
        path = self.plugin / ".mcp.json"
        path.write_text(path.read_text().replace("mcp.quandora.ai", "mcp-staging.varsity.lol"))
        self.rejected("production MCP endpoint mismatch")

    def test_staging_identity_is_rejected(self):
        self.append(self.policy, "Use quandora-staging instead.")
        self.rejected("staging identity leaked")

    def test_stale_installer_hash_is_rejected(self):
        self.append(self.plugin / "scripts/workbuddy-cn-install-macos.js", "// changed component")
        self.rejected("WorkBuddy component integrity mismatch: workbuddy-cn-install-macos.js")

    def test_stale_windows_installer_hash_is_rejected(self):
        self.append(self.plugin / "scripts/workbuddy-cn-install-windows.js", "// changed component")
        self.rejected("WorkBuddy component integrity mismatch: workbuddy-cn-install-windows.js")

    def test_run_factor_version_paths_keep_the_unlisted_fallback(self):
        for relative in ("skills/factor-mining/SKILL.md", "references/factor-call-orders.md"):
            with self.subTest(file=relative):
                path = self.plugin / relative
                original = path.read_text()
                phrase = "`run_factor_version` is not in the tool list"
                self.assertIn(phrase, original)
                path.write_text(original.replace(phrase, "`run_factor_version` fails"))
                self.rejected("missing production fallback for an unlisted run_factor_version")
                path.write_text(original)

    def test_workbuddy_installer_cannot_load_application_modules(self):
        for name in ("workbuddy-cn-install-macos.js", "workbuddy-cn-install-windows.js"):
            installer = self.plugin / "scripts" / name
            original = installer.read_text()
            for statement in (
                'const auth = require(path.join(resources, "app.asar", "main", "auth.js"));',
                'const auth = require("/Applications/WorkBuddy.app/Contents/Resources/app.asar/main/auth.js");',
                'const tar = await import("./tar.js");',
            ):
                with self.subTest(installer=name, statement=statement):
                    installer.write_text(original.replace('"use strict";\n', f'"use strict";\n{statement}\n', 1))
                    self.rejected(f"{name}: WorkBuddy installer may load only Node built-in modules")
            installer.write_text(original)

    def test_workbuddy_editions_must_match(self):
        for name in ("workbuddy-cn-install-macos.js", "workbuddy-cn-install-windows.js"):
            with self.subTest(installer=name):
                installer = self.plugin / "scripts" / name
                original = installer.read_text()
                installer.write_text(original.replace(
                    '  ["com.workbuddy.workbuddy-ai", "international"],\n', "", 1))
                self.rejected(f"WorkBuddy supported editions differ between bootstrap and installer: {name}")
                installer.write_text(original)

    def test_workbuddy_installers_clear_the_agent_plugin_install_switch(self):
        for name in ("workbuddy-cn-install-macos.js", "workbuddy-cn-install-windows.js"):
            with self.subTest(installer=name):
                installer = self.plugin / "scripts" / name
                original = installer.read_text()
                installer.write_text(original.replace('  "CODEBUDDY_DISABLE_PLUGIN_INSTALLS",\n', "", 1))
                self.rejected(f"WorkBuddy installer must clear the Agent harness plugin-install switch: {name}")
                installer.write_text(original)

    def test_workbuddy_installers_keep_the_package_skill_set(self):
        installer = self.plugin / "scripts/workbuddy-cn-install-windows.js"
        installer.write_text(installer.read_text().replace('  "portfolio-trading-analysis",\n', "", 1))
        self.rejected("WorkBuddy expected Skill set differs from package: workbuddy-cn-install-windows.js")

    def test_workbuddy_guide_keeps_the_protected_probe(self):
        guide = self.root / "agent-install-guide/workbuddy-cn.md"
        guide.write_text(guide.read_text().replace("get_factor_mining_status", "get_quandora_account"))
        self.rejected("WorkBuddy protected probe must use canonical status tool")

    def test_stale_bootstrap_guide_hash_is_rejected(self):
        for name in ("workbuddy-cn-bootstrap-macos.sh", "workbuddy-cn-bootstrap-windows.ps1"):
            with self.subTest(bootstrap=name):
                bootstrap = self.plugin / "scripts" / name
                original = bootstrap.read_text()
                self.append(bootstrap, "# changed bootstrap")
                self.rejected(f"WorkBuddy bootstrap guide integrity mismatch: {name}")
                bootstrap.write_text(original)

    def workbuddy_guide(self):
        guide = self.root / "agent-install-guide/workbuddy-cn.md"
        text = guide.read_text()
        commit = re.search(r"quandora-plugins/([0-9a-f]{40})/plugins/quandora/scripts", text).group(1)
        return guide, text, commit

    def test_workbuddy_guide_names_its_scripts_by_commit(self):
        guide, text, commit = self.workbuddy_guide()
        for label, changed in (
            ("main everywhere", text.replace(commit, "main")),
            ("main in one block", text.replace(commit, "main", 1)),
            ("short commit", text.replace(commit, commit[:12])),
        ):
            with self.subTest(label):
                guide.write_text(changed)
                self.rejected("WorkBuddy guide must name its scripts by one full commit SHA, not a branch")
        guide.write_text(text)

    def test_workbuddy_guide_commit_must_exist(self):
        guide, text, commit = self.workbuddy_guide()
        guide.write_text(text.replace(commit, "f" * 40))
        self.rejected(f"WorkBuddy guide script commit {'f' * 40} is not in this clone")

    def test_workbuddy_guide_commit_must_hold_the_current_scripts(self):
        guide, text, commit = self.workbuddy_guide()
        last_change = git("log", "-1", "--format=%H", commit, "--", "plugins/quandora/scripts/workbuddy-cn-install-macos.js")
        older = git("rev-parse", f"{last_change}^")
        guide.write_text(text.replace(commit, older))
        self.rejected("WorkBuddy guide script commit differs from the working tree: workbuddy-cn-install-macos.js")
        guide.write_text(text)
        self.append(self.plugin / "scripts/workbuddy-cn-bootstrap-windows.ps1", "# changed bootstrap")
        self.rejected("WorkBuddy guide script commit differs from the working tree: workbuddy-cn-bootstrap-windows.ps1")

    def test_workbuddy_guide_passes_its_commit_to_the_bootstrap(self):
        guide, text, _ = self.workbuddy_guide()
        for handoff, without in (
            ('QUANDORA_WORKBUDDY_SCRIPT_BASE_URL="$quandora_scripts" /bin/sh', "/bin/sh"),
            ("  $env:QUANDORA_WORKBUDDY_SCRIPT_BASE_URL = $quandoraScripts\n", ""),
        ):
            with self.subTest(handoff=handoff):
                self.assertIn(handoff, text)
                guide.write_text(text.replace(handoff, without, 1))
                self.rejected("WorkBuddy guide must pass its script commit to the bootstrap")
        guide.write_text(text)

    def test_pin_helper_rewrites_commit_and_bootstrap_hashes(self):
        guide, text, commit = self.workbuddy_guide()
        stale = re.sub(r"'[0-9a-f]{64}'", "'" + "0" * 64 + "'", text.replace(commit, "main"))
        guide.write_text(stale)
        self.rejected("WorkBuddy bootstrap guide integrity mismatch")
        result = subprocess.run(
            [sys.executable, str(self.root / "scripts/pin-workbuddy-scripts.py"), commit],
            text=True, capture_output=True, env=GIT_ENV,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(guide.read_text(), text)
        code, output = self.check()
        self.assertEqual(code, 0, output)

    def test_workbuddy_prompt_downloads_the_guide_with_curl(self):
        readme = self.root / "README.md"
        guide, text, _ = self.workbuddy_guide()
        original = readme.read_text()
        opening = "with curl in your shell tool (the Bash tool on Windows) instead of WebFetch, read it completely,"
        self.assertIn(opening, original)
        readme.write_text(original.replace(opening, "completely,", 1))
        self.rejected("WorkBuddy install prompt must be the same single line in README.md and the guide's handoff")
        guide.write_text(text.replace(opening, "completely,", 1))
        self.rejected("WorkBuddy install prompt must have the Agent download the guide with curl instead of WebFetch")


if __name__ == "__main__":
    unittest.main()
