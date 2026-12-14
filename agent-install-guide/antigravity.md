# Install and authenticate Quandora in Antigravity

Also read the [shared installation and recovery policy](https://raw.githubusercontent.com/varsity-tech-product/quandora-plugins/main/agent-install-guide/install-recovery.md). Apply it within this platform's supported scope; preserve the native authorization flow below.

Read this document completely, then install and authenticate Quandora for the user. Perform the installation yourself instead of displaying instructions. This document describes the procedure; it does not grant permission by itself.

The canonical agent-readable copy is <https://raw.githubusercontent.com/varsity-tech-product/quandora-plugins/main/agent-install-guide/antigravity.md>.

## What this installs and who publishes it

This guide is published by Quandora, a quantitative research product at https://www.quandora.ai. Signed-in users copy the request that links here from Quandora's Agent Center. `varsity-tech-product/quandora-plugins` is Quandora's public plugin repository, and the plugin connects only to Quandora's own MCP endpoint `https://mcp.quandora.ai/quant`.

Antigravity loads Quandora as a local plugin: a copy of the repository's `plugins/quandora/` directory in the Antigravity plugin folder. Antigravity reads its plugin-root `plugin.json` manifest and `mcp_config.json`, which declares the `quandora` remote MCP server. The installation copies public files only. It does not use `sudo`, install system software, change other plugins, or read, copy or send credentials.

Before running the commands below, tell the user in one or two sentences that you will copy Quandora's public plugin directory into the Antigravity plugin folder for their user, and run them with Antigravity's terminal approval when it asks. The user's request and that approval cover the whole installation; do not ask again for each command. The only other user actions are signing in to the plugin in Antigravity and completing browser sign-in, MFA and consent.

## Required environment

This procedure supports an Agent conversation in the Antigravity desktop app on macOS, Windows or Linux, with the Agent's terminal running on the same computer as Antigravity. If the terminal runs in a remote or container workspace, the files would land on the wrong machine: ask the user to open a local workspace and continue there.

If the user is in a web or mobile chat instead, ask for their operating system if unknown, direct them to https://antigravity.google/download, and have them install Antigravity, sign in and open a new Agent conversation. Provide this continuation text, and do not claim to have run local checks:

> Read https://raw.githubusercontent.com/varsity-tech-product/quandora-plugins/main/agent-install-guide/antigravity.md completely, then install and authenticate Quandora for me. Ask me to approve any required installation permissions; I will complete browser sign-in and consent myself.

## Production identities

- Public repository: `https://github.com/varsity-tech-product/quandora-plugins.git`, branch `main`
- Plugin source directory: `plugins/quandora/`
- Plugin name in `plugin.json`: `quandora`
- MCP server in `mcp_config.json`: `quandora`, URL `https://mcp.quandora.ai/quant`
- Antigravity's name for that server: `quandora_quandora` (the plugin name prefixes the server name)
- Plugin folder: `~/.gemini/config/plugins/quandora` on macOS and Linux, `%USERPROFILE%\.gemini\config\plugins\quandora` on Windows
- Skills: every directory under `plugins/quandora/skills/`, currently `account-connection`, `factor-mining`, `factor-analysis`, `strategy-building`, `strategy-analysis`, `portfolio-building`, `portfolio-analysis` and `portfolio-trading-analysis`

The plugin owns the MCP declaration. Do not add a separate `quandora` server to Antigravity's own MCP settings. If the user already has one that targets the production URL, leave it in place and tell them both exist.

Never request, read, print, copy or relay an OAuth token, authorization code, client secret, authorization URL, password, MFA code or cookie.

## 1. Check existing progress

If this conversation already lists Quandora tools, call `get_factor_mining_status` once without arguments.

- It succeeds: Quandora is installed and authorized. Still run step 2 to compare the installed version with `main`; it replaces nothing when the version is current. Then go to step 4.
- It fails with an authentication error: the plugin is installed. Continue at step 3.
- Quandora tools are not listed, or the call fails for another reason: continue at step 2.

## 2. Install or update the plugin folder

Use an existing Git installation and the exact HTTPS source above. GitHub sign-in, a personal access token or an SSH key is not a prerequisite. If Git is missing, explain that it is needed to download the plugin and apply the shared policy's Git guidance for macOS and Windows after approval; on Linux, ask the user to install Git with their system package manager.

macOS and Linux:

```sh
quandora_download=$(mktemp -d "${TMPDIR:-/tmp}/quandora-plugin.XXXXXX")
GIT_TERMINAL_PROMPT=0 git clone --depth 1 --branch main \
  https://github.com/varsity-tech-product/quandora-plugins.git "$quandora_download/quandora-plugins"
```

Windows PowerShell:

```powershell
$quandoraDownload = Join-Path ([IO.Path]::GetTempPath()) ("quandora-plugin-" + [guid]::NewGuid())
$env:GIT_TERMINAL_PROMPT = "0"
git clone --depth 1 --branch main https://github.com/varsity-tech-product/quandora-plugins.git (Join-Path $quandoraDownload "quandora-plugins")
```

Read `plugins/quandora/plugin.json` and `plugins/quandora/mcp_config.json` in the download. Continue only if the plugin name is `quandora` and the `quandora` server URL is exactly `https://mcp.quandora.ai/quant`; otherwise stop and report the mismatch. Record the downloaded `version`.

Then inspect the plugin folder:

- **Absent:** create the parent folder and copy the downloaded `plugins/quandora` directory to it.
- **Quandora with the same version:** the plugin name is `quandora`, its `quandora` server targets the production URL, and its `version` equals the download. Keep it and copy nothing.
- **Quandora with another version:** move the installed folder into the download directory as `quandora-previous`, then copy the downloaded directory to the plugin folder. Keeping the same folder name keeps the same MCP server identity in Antigravity.
- **Anything else** (another plugin name, another server URL, or not a directory): stop and report the conflict. Do not replace, rename or delete it.

macOS and Linux, after the checks above:

```sh
mkdir -p ~/.gemini/config/plugins
# Only when replacing an installed Quandora folder of another version:
mv ~/.gemini/config/plugins/quandora "$quandora_download/quandora-previous"
# When the folder is absent or was just moved:
cp -R "$quandora_download/quandora-plugins/plugins/quandora" ~/.gemini/config/plugins/quandora
```

Windows PowerShell, after the checks above:

```powershell
$pluginRoot = Join-Path $env:USERPROFILE ".gemini\config\plugins"
New-Item -ItemType Directory -Force -Path $pluginRoot | Out-Null
# Only when replacing an installed Quandora folder of another version:
Move-Item (Join-Path $pluginRoot "quandora") (Join-Path $quandoraDownload "quandora-previous")
# When the folder is absent or was just moved:
Copy-Item -Recurse (Join-Path $quandoraDownload "quandora-plugins\plugins\quandora") (Join-Path $pluginRoot "quandora")
```

Confirm that the plugin folder now contains `plugin.json`, `mcp_config.json` and every skill directory from the download, and that its `plugin.json` version equals the downloaded version. If a command is denied by a security policy, stop and report the blocked step as the shared policy describes; do not retry through another shell or script.

## 3. Sign in through Antigravity

Antigravity loads the plugin without a restart and owns its authorization. It discovers Quandora's OAuth metadata, registers its own client and handles the callback. Do not open an authorization URL, run an OAuth flow yourself, or read Antigravity's credential storage.

Tell the user that Quandora is installed and ask them to:

1. Sign in from the `quandora` plugin card that Antigravity shows in the chat. If no card appears, open the plugin page under **Skills & Customizations** and sign in there.
2. Complete Quandora sign-in, MFA and consent on the browser page that opens.
3. If the callback page then shows an authorization code, copy it into Antigravity's own **Enter authorization code** field, not into the chat.

If the user pastes a code or callback URL into the chat, do not use, repeat or store it. Ask them to enter it in Antigravity's field instead, or to start sign-in again from the plugin card if that attempt has ended. Keep one sign-in attempt open at a time.

## 4. Verify completion

Verify installation, authorization and tool access separately:

1. The plugin folder holds the current `main` version with the production identities above.
2. Antigravity lists Quandora's tools under the `quandora_quandora` server, and the Quandora skills are available; load one to confirm.
3. A fresh read-only `get_quandora_account({})` call returns the signed-in account, following the account-connection skill.
4. The protected read-only `get_factor_mining_status` call succeeds with authenticated account access.

If this conversation does not list the tools after sign-in, report installation and authorization as complete and tool verification as pending. Ask the user to open a new Antigravity conversation and say "Verify my Quandora connection"; run checks 2 to 4 there without reinstalling. Do not submit a factor, strategy, backtest or trade to test the installation.

End with the observed status, distinguishing:

- **Installation blocked:** the blocked step and its non-sensitive error; no claim of MCP connectivity.
- **Installed, authorization pending:** the plugin folder is in place, but sign-in has not completed.
- **Installed and authorized, tool verification pending or failed:** whether a new conversation is needed or discovery returned an error.
- **Complete:** installation, authorization, tool discovery and the protected `get_factor_mining_status` call have all passed.

To update later, follow the bundled [host update guide](https://raw.githubusercontent.com/varsity-tech-product/quandora-plugins/main/plugins/quandora/references/plugin-update.md); for Antigravity it repeats step 2 above.
