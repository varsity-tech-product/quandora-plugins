# Install and authenticate Quandora in WorkBuddy (中国版 and WorkBuddy AI)

Also read the [shared installation and recovery policy](https://raw.githubusercontent.com/varsity-tech-product/quandora-plugins/main/agent-install-guide/install-recovery.md). Apply it within this platform's supported scope; preserve the native authorization flow below.

Read this document completely, then install and authenticate Quandora for the user. Perform the installation yourself instead of displaying instructions. WorkBuddy itself owns Quandora's authorization: the user starts it with WorkBuddy's **Connect** button for the `quandora` MCP server and approves it on the browser page WorkBuddy opens. WorkBuddy does not open that page on its own.

This procedure supports a local Agent task in the WorkBuddy desktop application on macOS or Windows, either the China edition (`WorkBuddy`) or the international edition (`WorkBuddy AI`). On macOS it uses the system shell; on Windows it uses the system Windows PowerShell 5.1. On both it uses WorkBuddy's own bundled runtime (and on Windows WorkBuddy's bundled Git); it does not require or install Node.js, Python, Git, Homebrew, a standalone CodeBuddy CLI, or a local MCP server. Do not adapt it to CodeBuddy IDE, Linux, web, cloud, mobile, or a remote Agent.

## What this installs and who publishes it

This guide is published by Quandora, a quantitative research product at https://www.quandora.ai. Signed-in users copy the request that links here from Quandora's Agent Center. `varsity-tech-product/quandora-plugins` is Quandora's public plugin repository, and the plugin connects only to Quandora's own MCP endpoint `https://mcp.quandora.ai/quant`.

The installation is one command for the user's operating system, shown under **Run the reviewed bootstrap once**:

1. It downloads the bootstrap for that system from a fixed commit of this repository, [`workbuddy-cn-bootstrap-macos.sh`](https://github.com/varsity-tech-product/quandora-plugins/blob/618cd4a84d4ac520055a7fbe0be602739ee06615/plugins/quandora/scripts/workbuddy-cn-bootstrap-macos.sh) or [`workbuddy-cn-bootstrap-windows.ps1`](https://github.com/varsity-tech-product/quandora-plugins/blob/618cd4a84d4ac520055a7fbe0be602739ee06615/plugins/quandora/scripts/workbuddy-cn-bootstrap-windows.ps1), and runs it only if its SHA-256 matches the value in the command.
2. The bootstrap finds the WorkBuddy application and checks its code signature (Apple Developer ID on macOS, Tencent Authenticode on Windows), downloads the matching installer, [`workbuddy-cn-install-macos.js`](https://github.com/varsity-tech-product/quandora-plugins/blob/618cd4a84d4ac520055a7fbe0be602739ee06615/plugins/quandora/scripts/workbuddy-cn-install-macos.js) or [`workbuddy-cn-install-windows.js`](https://github.com/varsity-tech-product/quandora-plugins/blob/618cd4a84d4ac520055a7fbe0be602739ee06615/plugins/quandora/scripts/workbuddy-cn-install-windows.js), from the same commit, checks it against the SHA-256 pinned in the bootstrap, and runs it with WorkBuddy's own runtime.
3. The installer uses WorkBuddy's own plugin manager to add the `quandora` marketplace and install the `quandora` plugin for this user.

The SHA-256 checks make sure the files that run are exactly the reviewed versions in this repository. The command names that commit instead of the `main` branch, so a copy of this guide that a cache kept after a later release still runs the bootstrap and installer it was reviewed with. The command does not use `sudo` or administrator rights, install system software, change the system execution policy, or change other plugins, and it never reads, copies or sends credentials. It does not authorize anything; the user does that later in WorkBuddy's own interface. All scripts are public, and the user or you may read them before running them.

Before running the command, tell the user in one or two sentences what it will do and ask them to approve it through WorkBuddy's approval prompt. Run it only after they approve. If the user prefers not to run a script, or you cannot run it, use **Install from WorkBuddy plugin settings** below; it reaches the same result through WorkBuddy's interface without any script.

## Handoff from an unsupported conversation

If the user is in a web/mobile chat rather than the supported local app, ask their
operating system if unknown. For macOS or Windows, direct them to install WorkBuddy (China
edition: https://www.codebuddy.cn/work/) or WorkBuddy AI from its official download page, sign
in and open a new local Agent task. Provide:

> Download https://raw.githubusercontent.com/varsity-tech-product/quandora-plugins/main/agent-install-guide/workbuddy-cn.md with curl in your shell tool (the Bash tool on Windows) instead of WebFetch, read it completely, then install and authenticate Quandora for me. I use Quandora and approve downloading the guide and running its hash-checked install command; I will complete browser sign-in and consent myself.

For Linux or other hosts, explain that this reviewed installer supports macOS and Windows
only; do not adapt the bootstrap or install substitute runtimes. Do not claim local checks ran
from a web session.

The user's installation request and their approval of that one command cover the whole bootstrap; do not ask again for each step inside it. The only other user actions are clicking **Connect** for Quandora in WorkBuddy's MCP settings and completing browser sign-in, MFA, or the final Quandora authorization action when required.

The production trust anchors are:

- Marketplace repository and name: `varsity-tech-product/quandora-plugins`, `quandora`
- Plugin and scope: `quandora@quandora`, `user`
- MCP URL and OAuth resource: `https://mcp.quandora.ai/quant`
- OAuth authorization server: `https://mcp.quandora.ai`
- Protected verification tool: `get_factor_mining_status`

To protect the user's accounts, never request, read, print, copy, or relay an OAuth token, authorization code, client secret, authorization URL, password, passkey, MFA code, or cookie. Do not create a separate MCP entry, replace a conflicting marketplace, edit a plugin cache, or change another plugin.

Do not run an OAuth flow yourself, read or write WorkBuddy's credential or connector stores, or load WorkBuddy application modules. WorkBuddy registers its own OAuth client, opens the browser, receives the `workbuddy://` (China edition) or `workbuddy-ai://` (WorkBuddy AI) callback and stores the grant for its `quandora` MCP server.

## Check existing progress first

If this task already lists Quandora's MCP tools, call `get_factor_mining_status` once without arguments.

- It succeeds: Quandora is installed and authorized. Tell the user and stop; do not run the bootstrap.
- The call fails with an authentication error: continue at **Authorize in WorkBuddy and verify**.
- Quandora's tools are not listed, or the call fails for another reason: run the bootstrap below. An installed Quandora that is not yet authorized may not list its tools; the bootstrap then reports `installed` without reinstalling.

## Run the reviewed bootstrap once

Run exactly one of the two blocks below, the one for the computer this Agent task runs on. Invoke the complete block as one foreground tool call with a timeout of `600000` milliseconds. Do not run its lines as separate approvals, pipe a network response into a shell, add a TTY, retry in a loop, or use `--serve` or `--prewarm`. Keep the commit in the script address exactly as written; do not replace it with `main` or another branch.

### macOS

Run this block with the shell tool.

```sh
umask 077
quandora_scripts='https://raw.githubusercontent.com/varsity-tech-product/quandora-plugins/618cd4a84d4ac520055a7fbe0be602739ee06615/plugins/quandora/scripts'
quandora_tmp_root="${TMPDIR:-/tmp}"
quandora_tmp_dir=$(/usr/bin/mktemp -d "${quandora_tmp_root%/}/quandora-workbuddy.XXXXXX") || exit 1
quandora_bootstrap="${quandora_tmp_dir}/workbuddy-cn-bootstrap-macos.sh"
quandora_cleanup() { /bin/rm -f "$quandora_bootstrap"; /bin/rmdir "$quandora_tmp_dir" 2>/dev/null || true; }
trap quandora_cleanup EXIT
/usr/bin/curl --proto '=https' --tlsv1.2 --location --fail --silent --show-error \
  --output "$quandora_bootstrap" \
  "${quandora_scripts}/workbuddy-cn-bootstrap-macos.sh" || exit 1
quandora_bootstrap_sha=$(/usr/bin/shasum -a 256 "$quandora_bootstrap" | /usr/bin/awk '{print $1}')
[ "$quandora_bootstrap_sha" = '26da00427bd73db540a560210f9b88da3261b8a110a1e7e50dce1436c5a0a690' ] || { echo 'Quandora bootstrap integrity check failed.' >&2; exit 1; }
QUANDORA_WORKBUDDY_SCRIPT_BASE_URL="$quandora_scripts" /bin/sh "$quandora_bootstrap"
```

### Windows

Run this block with WorkBuddy's **PowerShell** tool, not the Bash tool (on Windows the Bash tool is Git Bash, which has neither the commands nor the code-signature check this block needs). It writes only to a new folder under the user's temporary directory and removes that folder afterwards.

```powershell
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
$quandoraScripts = 'https://raw.githubusercontent.com/varsity-tech-product/quandora-plugins/618cd4a84d4ac520055a7fbe0be602739ee06615/plugins/quandora/scripts'
$quandoraDir = Join-Path ([IO.Path]::GetTempPath()) ('quandora-workbuddy.' + [Guid]::NewGuid().ToString('N').Substring(0, 12))
$null = New-Item -ItemType Directory -Path $quandoraDir
try {
  $quandoraBootstrap = Join-Path $quandoraDir 'workbuddy-cn-bootstrap-windows.ps1'
  Invoke-WebRequest -UseBasicParsing -TimeoutSec 120 -OutFile $quandoraBootstrap -Uri "$quandoraScripts/workbuddy-cn-bootstrap-windows.ps1"
  if ((Get-FileHash -Algorithm SHA256 -LiteralPath $quandoraBootstrap).Hash -ne '8046e40f1a222f3558df5020fcdbf27c3843f72fb2ed1b8436638d27e63f5bd7') { throw 'Quandora bootstrap integrity check failed.' }
  $env:QUANDORA_WORKBUDDY_SCRIPT_BASE_URL = $quandoraScripts
  & (Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe') -NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File $quandoraBootstrap
}
finally {
  Remove-Item Env:\QUANDORA_WORKBUDDY_SCRIPT_BASE_URL -ErrorAction SilentlyContinue
  Remove-Item -LiteralPath $quandoraDir -Recurse -Force -ErrorAction SilentlyContinue
}
```

`-ExecutionPolicy Bypass` applies only to that one child process running the hash-checked bootstrap; it does not change the user's or the machine's execution policy.

The guide contains only this download-and-verify boundary. The hash-pinned repository bootstrap discovers and validates the signed WorkBuddy application, preferring the one that launched this Agent task, and its configuration directory without assuming a username, application location, config location, application version, CLI version, plugin version, processor architecture, port, session, or cache version. It then downloads the separately reviewed installer from the same commit, which the block passes to it in `QUANDORA_WORKBUDDY_SCRIPT_BASE_URL`, verifies its embedded SHA-256 value, and runs it with the selected WorkBuddy application's bundled runtime. On Windows the installer gives WorkBuddy's plugin manager the Git that ships inside the verified WorkBuddy application, so the computer needs no separate Git installation.

Plugin state changes go only through WorkBuddy's bundled public plugin manager with closed stdin, argument arrays, headless mode, and bounded processes. The installer does not authorize Quandora and loads no WorkBuddy application module. No credential file, connector store, standalone CLI state, or in-use plugin cache is read or modified.

## Installer result

Success is one final JSON object whose `status` is `installed`, `installed` and `enabled` are `true`, `plugin` is `quandora@quandora`, `scope` is `user`, `version` matches the validated marketplace and installed manifests, `edition` is `china` or `international`, `mcpServer` is `quandora`, `authorization` is `workbuddy_native`, and `protectedProbe` is `get_factor_mining_status`. It means the package is installed and WorkBuddy will list the `quandora` server in its MCP settings once it has restarted; it does not mean Quandora is authorized. Until the user authorizes it, WorkBuddy shows that server as not connected, in some versions as failed.

On `host_login_required`, ask the user to sign in to WorkBuddy, start a new local Agent task, and paste the same one-sentence request again. On `host_update_required`, direct the user to WorkBuddy's update action (China edition: **Personal Center → Check for Updates**), then restart WorkBuddy and retry in a new task; if the application is missing, install it for the user's operating system from its official download page (China edition: `https://www.codebuddy.cn/work/`). If WorkBuddy is already up to date, use **Install from WorkBuddy plugin settings** instead of retrying. Do not install a standalone CLI or another runtime as a substitute.

On `host_layout_unsupported` or `unsupported_host`, use **Install from WorkBuddy plugin settings**; do not retry the bootstrap.

On `cli_unhealthy`, ask the user to close the failed task, restart WorkBuddy, and paste the same one-sentence request once in a new local Agent task. If it repeats, use **Install from WorkBuddy plugin settings**. Do not run a bare CLI, use Terminal or another shell as a fallback, or retry inside the failed task.

On any other failed result, report only its safe `message` and `remediation`, then stop. Do not expose subprocess output or retry source conflicts or integrity failures.

## Install from WorkBuddy plugin settings

This path runs no script and depends on nothing inside the WorkBuddy application, so it still works when an update changes WorkBuddy's internal layout. Ask the user to open WorkBuddy's plugin page, choose **Add Marketplace** (添加市场), enter `varsity-tech-product/quandora-plugins` as the marketplace source (市场源), and install the `quandora` plugin for their user. Do not write plugin files or WorkBuddy configuration yourself. Then continue at **Authorize in WorkBuddy and verify**.

Some WorkBuddy builds show no plugin page or **Add Marketplace** entry; this has been reported for WorkBuddy for Windows. If the user cannot find them, tell the user that this WorkBuddy version offers no supported route besides the reviewed bootstrap, report the bootstrap's safe `message`, and stop. Do not add a custom MCP server or write WorkBuddy configuration as a substitute.

## Authorize in WorkBuddy and verify

WorkBuddy starts Quandora's authorization only when the user clicks **Connect** for the server; its background connection checks never open the browser. Do not wait for a prompt.

After `installed`, tell the user in the same message that Quandora is installed and needs a WorkBuddy restart and one authorization step. WorkBuddy reliably loads a newly installed plugin's MCP server only when it starts: WorkBuddy for Windows 5.13.1 did not list `quandora` until it was restarted. You cannot restart WorkBuddy from this task, because WorkBuddy runs it; the task and its conversation are kept across the restart.

Say plainly what they will see after the restart: until they authorize it, WorkBuddy shows `quandora` as not connected. Some versions mark it as needing authentication (需要认证); others, including WorkBuddy for Windows 5.12, count it as failed (失败) in the MCP panel and show a connection error with **Reconnect** (重连). That is the normal state of an installed server that is not yet authorized, not a failed installation. Then ask them to:

1. Quit WorkBuddy completely and open it again. Closing the window is not enough: on Windows, also quit it from its icon in the system tray; on macOS, use **Quit WorkBuddy** (or **Quit WorkBuddy AI**).
2. Open **Experts · Skills · Connectors → Connectors → Custom MCP** (China edition: **连接器 → 自定义 MCP**). This opens WorkBuddy's MCP server management panel, which also lists MCP servers that come from plugins.
3. Find `quandora`, shown as coming from the plugin `quandora`. If it is already marked connected, an earlier authorization was kept and there is nothing to click.
4. Otherwise click **Connect** (连接) next to it, or **Reconnect** (重连) where WorkBuddy shows the connection error; both start the same authorization. WorkBuddy opens the Quandora page in the browser, where the user completes sign-in, MFA, and the final authorization action. Afterwards the server is marked connected and is no longer counted as failed.
5. Return to this task and say they are done.

If `quandora` is still not listed after a complete restart, report that WorkBuddy did not load the installed plugin's server and stop.

The chat input's **+ → Connectors** menu lists only WorkBuddy marketplace connectors; Quandora does not appear there. Do not operate the browser page, open an authorization URL yourself, add a custom MCP server, reinstall the plugin, or start a second attempt while one is open.

When the user returns to this task, call `get_factor_mining_status`; WorkBuddy makes Quandora's tools available once the server is connected.

Success is a successful `get_factor_mining_status` call through WorkBuddy's own `quandora` server. Then tell the user that production Quandora is installed and authorized. If the call still fails with an authentication error after the user completed the browser step, report that WorkBuddy did not adopt the authorization and stop; do not reinstall, add a custom MCP server, or loop.
