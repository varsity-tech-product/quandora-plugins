<p align="center">
  <img src="assets/banner.png" alt="Quandora" width="100%">
</p>

# Quandora Plugins

<p align="center">
  <a href="https://quandora.ai"><img src="https://img.shields.io/badge/Built%20by-Quandora-F28C00?style=flat" alt="Built by Quandora"></a>
  <a href="https://t.me/quandora_ai"><img src="https://img.shields.io/badge/Join-Telegram-26A5E4?style=flat&logo=telegram&logoColor=white" alt="Join Telegram"></a>
  <a href="https://x.com/quandora_labs"><img src="https://img.shields.io/badge/Follow-%40quandora__labs-000000?style=flat&logo=x&logoColor=white" alt="Follow on X"></a>
</p>

Quandora connects supported hosts to the production MCP service for Factor, Strategy and
Portfolio research, Simulation management and read-only Live analysis.

## Included workflows

| Skill | User goal |
| --- | --- |
| Quandora Account | Connect, reauthorize, switch accounts, verify the active identity, and report problems to the Quandora team. |
| Factor Mining | Turn a research hypothesis into a validated Factor and backtest. |
| Factor Analysis | Diagnose exact Factor evidence and propose controlled improvements. |
| Strategy Building | Choose Factors from the strategy library, create or revise a Strategy, and submit requested backtests. |
| Strategy Analysis | Diagnose a Strategy backtest and provide a reusable Strategy logic card. |
| Portfolio Building | Select complementary Strategies, allocate initial capital, build/backtest, discover, favorite or share a Portfolio. |
| Portfolio Analysis | Evaluate an existing Portfolio backtest against its actual members and declared baselines. |
| Portfolio Trading Analysis | Manage Simulation accounts/runs and analyze Simulation or real Live forward evidence. |

The plugin exposes eight Skill directories to each supported host: account management, six
backtest research workflows and one forward-test workflow. Account authorization uses the
host capabilities actually available; the bundled CLI fallback is specific to Codex. Analysis-only requests
are read-only apart from recording their conclusion in the private research notebook, which every
research Skill reads before deciding. Explicit Simulation management uses supported writes; real
Live remains read-only.
Authentication, tool schemas, admission and financial facts remain server-owned. See
[research workflows and evidence](plugins/quandora/references/research-workflows.md).

### Install

#### Codex

Codex Desktop:

```
Source: varsity-tech-product/quandora-plugins
Git ref: leave blank
Plugin: quandora@quandora
```

The agent-readable guides also handle users starting in a web conversation: they
provide the official desktop download and a continuation prompt for a supported
local session. Public GitHub distribution does not require a GitHub account.
The agent checks existing tools, recovers supported installation failures, and
asks only for required approvals or sign-in/consent. See the
[shared recovery policy](agent-install-guide/install-recovery.md) and
[verification checklist](agent-install-guide/verification.md).

You can also ask Codex Desktop to install and connect Quandora for you:

```
Read https://raw.githubusercontent.com/varsity-tech-product/quandora-plugins/main/agent-install-guide/chatgpt.md completely, then install and authenticate Quandora for me. Ask me to approve any required installation permissions; I will complete browser sign-in and consent myself.
```

Codex may ask before running the Codex CLI setup commands. These commands install the Quandora plugin into Codex, write Codex plugin/MCP configuration, and open Quandora OAuth. They do not grant Quandora access to your local files.

Codex CLI:

```bash
codex plugin marketplace add varsity-tech-product/quandora-plugins
codex plugin add quandora@quandora
```

Authorize when prompted. If Codex does not open the authorization flow automatically, use:

```bash
codex mcp login quandora
```

After installation or authorization, open a new chat. If Codex Desktop still does not expose Quandora tools, fully quit and reopen Codex Desktop.

When a Quandora connection is unavailable, follow the installation guide to identify the failed stage and resume there. Do not reinstall a working plugin for an OAuth or tool-discovery failure. OAuth and credentials remain host-managed: agents must never request API keys, bearer tokens, authorization codes, access tokens, refresh tokens, PKCE verifiers, or pasted credentials.

#### Claude

Claude Desktop Code supports an Agent-readable one-sentence installation flow:

```text
Read https://raw.githubusercontent.com/varsity-tech-product/quandora-plugins/main/agent-install-guide/claude.md completely, then install and authenticate Quandora for me. Ask me to approve any required installation permissions; I will complete browser sign-in and consent myself.
```

The linked guide supports local Claude Desktop Code and local Claude Code CLI sessions on macOS or Windows, uses the official Claude Code plugin and MCP commands, and invokes the platform-native interactive OAuth path. The normal Chat tab uses the separate Connector workflow described below.

Claude Code in an interactive terminal:

```bash
claude plugin marketplace add varsity-tech-product/quandora-plugins
claude plugin install quandora@quandora
claude mcp login plugin:quandora:quandora
```

The plugin ships fixed-purpose OAuth launchers for Claude Desktop Code under `plugins/quandora/scripts/`: `claude-mcp-login-macos.sh` and `claude-mcp-login-windows.ps1`. The macOS launcher uses the operating system's `/usr/bin/script` PTY, and the Windows launcher uses Windows PowerShell 5.1 to open a native console. Both invoke only the official `claude mcp login plugin:quandora:quandora` flow, suppress OAuth output logging, and leave browser sign-in, MFA, and consent to the user.

Claude Desktop's normal Chat tab uses its Connector workflow rather than the local Claude Code plugin. Add and connect:

```text
Name: quandora
URL: https://mcp.quandora.ai/quant
```

Use Settings -> Connectors, click Connect, complete Quandora authorization in the browser, then start a new chat. Local result-folder archiving is guaranteed only in hosts that expose local file writes; Claude Desktop may instead provide downloadable files in its sandbox.

#### Grok Bot

Paste this request into a Grok Bot conversation with connector and skill-library capabilities:

```text
Read https://raw.githubusercontent.com/varsity-tech-product/quandora-plugins/main/agent-install-guide/grok-bot.md completely, then install and authenticate Quandora for me. Ask me to approve any required installation permissions; I will complete browser sign-in and consent myself.
```

The guide checks the host's available operations, reuses an existing production connection, and verifies the installed skills and authenticated read access.

#### Muse

Paste this request into a Muse conversation with Custom Connector capabilities:

```text
Read https://raw.githubusercontent.com/varsity-tech-product/quandora-plugins/main/agent-install-guide/muse.md completely, then install and authenticate Quandora for me. Ask me to approve any required installation permissions; I will complete browser sign-in and consent myself.
```

The [Muse guide](agent-install-guide/muse.md) supplies the production MCP endpoint, discovers current OAuth permissions and tools, loads current skills from the official repository, and requires an authenticated read before reporting completion. Muse must expose the connector, OAuth, and skill-loading capabilities described in the guide.

#### Cursor Desktop

In a new Cursor Desktop Agent chat, enter:

```text
/add-plugin quandora@https://github.com/varsity-tech-product/quandora-plugins
```

After installation, authenticate the plugin-provided `quandora` Remote MCP server in the browser, then start a new Agent chat before using Quandora.

#### CodeBuddy CLI

CodeBuddy CLI installs the plugin through its official plugin manager. If the standalone CLI is not installed, use the official installer for the host platform.

macOS and Linux:

```bash
curl -fsSL https://www.codebuddy.cn/cli/install.sh | bash
export PATH="$HOME/.local/bin:$PATH"
```

Windows PowerShell:

```powershell
irm https://www.codebuddy.cn/cli/install.ps1 | iex
$env:Path = "$env:USERPROFILE\AppData\Local\codebuddy\bin;$env:Path"
```

Install or update the Quandora plugin:

```bash
codebuddy plugin marketplace add varsity-tech-product/quandora-plugins --name quandora
codebuddy plugin install quandora@quandora --scope user
codebuddy plugin list --json
```

CodeBuddy uses the plugin-managed remote HTTP MCP server and opens its native browser authorization flow when the server connects. No Python, Node.js, local MCP server, or Quandora API key is required.

#### WorkBuddy (China edition and WorkBuddy AI)

On macOS or Windows, give a local WorkBuddy or WorkBuddy AI Agent this prompt. It asks the Agent to download the guide with curl because WorkBuddy's WebFetch can return an outdated copy for a while after the guide changes:

```text
Download https://raw.githubusercontent.com/varsity-tech-product/quandora-plugins/main/agent-install-guide/workbuddy-cn.md with curl in your shell tool (the Bash tool on Windows) instead of WebFetch, read it completely, then install and authenticate Quandora for me. I use Quandora and approve downloading the guide and running its hash-checked install command; I will complete browser sign-in and consent myself.
```

The guide downloads one hash-pinned, repo-owned bootstrap for the computer's operating system from a fixed commit of this repository, so a cached older copy of the guide still gets the scripts it pins: a POSIX shell script on macOS, or a Windows PowerShell 5.1 script on Windows that the Agent runs with WorkBuddy's PowerShell tool. That bootstrap discovers the signed local WorkBuddy application (China edition or WorkBuddy AI; Apple Developer ID on macOS, Tencent Authenticode on Windows), preferring the one that launched the Agent task, and its config directory, downloads and verifies the reviewed installer from the same commit, and runs it with WorkBuddy's bundled runtime. On Windows the plugin manager uses the Git bundled inside WorkBuddy, so no separate Git is needed. The installer closes CLI stdin, bounds every plugin-manager call, and installs and verifies the managed package. Authorization stays with WorkBuddy: WorkBuddy never opens it on its own, so the user quits and reopens WorkBuddy (it loads a newly installed plugin's server reliably only at startup), clicks **Connect** (or **Reconnect**) for `quandora` under **Connectors → Custom MCP**, approves Quandora in the browser page WorkBuddy opens, and returns to the same task. Until then WorkBuddy shows the server as not connected, and WorkBuddy for Windows counts it as failed; the guide tells the user this is the expected state before authorization. The Agent then verifies the protected `get_factor_mining_status` tool through WorkBuddy's `quandora` server. The installer loads no WorkBuddy application module and never touches its credential store. It does not require a fixed application path, config path, WorkBuddy/CLI/plugin version, standalone runtime, custom MCP server, or pasted credential. When the scripted path cannot run, the guide falls back to installing `quandora` from WorkBuddy's plugin settings.

#### Kimi Code CLI

Install the Quandora plugin directly from GitHub:

```text
/plugins install https://github.com/varsity-tech-product/quandora-plugins
```

Confirm the source, inspect the installation, and reload plugins:

```text
/plugins info quandora
/plugins reload
```

Start a new session, authorize the plugin-provided MCP server, and verify the connection:

```text
/mcp-config login plugin-quandora:quandora
/mcp
```

#### Antigravity

Paste this request into a new Antigravity conversation:

```text
Read https://raw.githubusercontent.com/varsity-tech-product/quandora-plugins/main/agent-install-guide/antigravity.md completely, then install and authenticate Quandora for me. Ask me to approve any required installation permissions; I will complete browser sign-in and consent myself.
```

The [Antigravity guide](agent-install-guide/antigravity.md) copies the plugin directory into the
Antigravity plugin folder, replaces an older Quandora copy, leaves sign-in to Antigravity, and
requires an authenticated read before reporting completion.

To install by hand: Antigravity loads `plugins/quandora/` as a local plugin through its plugin-root
`plugin.json` and `mcp_config.json`. Copy that directory into the Antigravity plugin root:

```sh
git clone --depth 1 https://github.com/varsity-tech-product/quandora-plugins.git
mkdir -p ~/.gemini/config/plugins
cp -R quandora-plugins/plugins/quandora ~/.gemini/config/plugins/quandora
```

On Windows, copy it to `%USERPROFILE%\.gemini\config\plugins\quandora`. Antigravity loads
the plugin without a restart and namespaces its MCP server as `quandora_quandora`.
Do not also add a global `quandora` MCP entry.

Sign in from the plugin card that Antigravity shows in chat, or from the plugin page under
**Skills & Customizations**. Complete Quandora sign-in and consent in the browser. If the
Antigravity callback page then shows an authorization code, copy it into Antigravity's own
**Enter authorization code** field; never paste it into a chat. Start a new conversation if the
Quandora tools are not yet listed.

## Use

In Codex, select **Quandora Account** from the Skill picker or reference
`$account-connection` and ask to show the current account, open authorization,
reauthorize, or switch accounts. Explicit authorization requests start a new native
flow even when already connected. You complete browser sign-in and consent; the
agent verifies the active account afterward. Ask it to report a problem and it files a
text report with the Quandora team after you confirm, then gives you the report reference. See the
[account workflow](plugins/quandora/skills/account-connection/SKILL.md).

Ask naturally or invoke a Skill explicitly when the host supports Skill commands:

```text
/quandora:factor-mining show public factor tasks
/quandora:factor-analysis analyze my latest factor result
/quandora:strategy-building list the factors available for a strategy
/quandora:portfolio-building combine these exact Strategies, backtest, and share when requested
/quandora:portfolio-analysis compare my Portfolio backtest with its actual members
/quandora:strategy-analysis analyze my latest completed strategy
/quandora:portfolio-trading-analysis analyze my Simulation performance or manage the selected account
```

Mutating workflows preserve existing explicit authorization across calls and Skills; ask only
for unresolved material choices or additional authorization. A timeout or ambiguous response is never treated as permission to create a
replacement command.

## Result files

When the host supports local files and the user requests or reaches the relevant export step,
verified Result Bundles are saved relative to the active workspace:

```text
Quandora result/factor/<factor_slug>.zip
Quandora result/strategy/<strategy_slug>.zip
```

The verified archive is retained without automatic extraction or reconstruction. Server-returned
metadata and manifests remain authoritative for readiness, contents, omissions, and integrity.

## Connection recovery and security

The Agent lets the host refresh the connection automatically first, then uses supported reconnect
or tool discovery and resumes the task. User interaction is limited to unavoidable sign-in or
consent after terminal authorization failure or an explicit host consent requirement. Do not
reinstall a working plugin, display token lifetimes, or ask users to run refresh commands.
Version diagnostics remain on demand and use the actual installed package metadata.
See [Connection and Security](plugins/quandora/references/connection-and-security.md) for bounded retries and
host-native fallbacks, and [Failed mutations](plugins/quandora/references/failed-mutations.md) for what to do
after a failed or unanswered mutating call. Never request secrets or bypass MCP with internal HTTP.

For missing workflow permissions in Codex Desktop, the Agent selects an available native
authorization action or the verified same-host official CLI. A plugin-management lookup failure
does not by itself end recovery. The user only handles required approval, sign-in or consent;
the Agent verifies the needed reads and resumes the task. See
[Codex authorization recovery](plugins/quandora/references/codex-authorization-recovery.md).

## License

Licensed under the Apache License 2.0. See [LICENSE](LICENSE).

## Keeping Quandora updated

Agents check the release on first use per session. With existing update authority, refresh the
marketplace before updating the installed plugin; preserve explicit pins and authentication.
See the [host update guide](agent-install-guide/update.md) for Codex, Claude Code, other-host
limits, and the distinction between installation and loading. Offline clients and cached sessions
may not receive release notices immediately.
