#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { spawn } = require("node:child_process");

// WorkBuddy China and WorkBuddy AI (international). The bootstrap verifies their
// shared Tencent Authenticode signature before this installer runs; the edition
// comes from the macOS bundle identifier the bundled CLI product file declares.
const SUPPORTED_EDITIONS = new Map([
  ["com.tencent.workbuddy.mac", "china"],
  ["com.workbuddy.workbuddy-ai", "international"],
]);
const MARKETPLACE_REPOSITORY = "varsity-tech-product/quandora-plugins";
const MARKETPLACE_NAME = "quandora";
const PLUGIN_ID = "quandora@quandora";
const PLUGIN_NAME = "quandora";
const MCP_URL = "https://mcp.quandora.ai/quant";
// WorkBuddy reads a plugin-root plugin.json as an Agent Plugins manifest and then
// takes MCP servers only from the Agent Plugins mcp.json. A root manifest without
// this $schema makes WorkBuddy drop the plugin's MCP server.
const AGENT_PLUGIN_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json";
const AGENT_MCP_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json";
const CLI_HEALTH_TIMEOUT_MS = 45 * 1000;
const CLI_TIMEOUT_MS = 2 * 60 * 1000;
const INSTALL_TIMEOUT_MS = 9 * 60 * 1000 + 30 * 1000;
const OUTPUT_LIMIT_BYTES = 1024 * 1024;
const DEFAULT_REMEDIATION = "Stop without retrying and report this safe failure.";
const CLI_REMEDIATION =
  "Close this failed task, restart WorkBuddy, and paste the same installation prompt once in a new local Agent task. If it repeats, update WorkBuddy from Personal Center first.";
const AGENT_ROUTING_ENV_KEYS = [
  "CODEBUDDY_SESSION_ID",
  "CODEBUDDY_TOOL_CALL_ID",
  "CODEBUDDY_CONVERSATION_REQUEST_ID",
  "CODEBUDDY_MCP_CONFIG",
  "CODEBUDDY_SERVICE_PROXY_URL",
  "CODEBUDDY_PROJECT_DIR",
  "CODEBUDDY_CURRENT_MODEL_ID",
  "CLAUDE_SESSION_ID",
  "CLAUDE_PROJECT_DIR",
  "SERVER__HOST",
  "SERVER__PORT",
];
// WorkBuddy's Agent harness sets these defaults for its embedded runtime, and the
// Agent's shell inherits them. With them the plugin manager loads no marketplace
// ("install lane disabled"), takes only in-process locks on WorkBuddy's plugin
// registry, or waits for an embedding host that a separate process never gets, so
// it must run without them, as WorkBuddy's standalone CLI does.
const AGENT_RUNTIME_ENV_KEYS = [
  "CODEBUDDY_DISABLE_PLUGIN_INSTALLS",
  "CODEBUDDY_IN_PROCESS_LOCKS",
  "CODEBUDDY_LIBRARY_RUNTIME",
];
const EXPECTED_SKILLS = [
  "account-connection",
  "factor-mining",
  "factor-analysis",
  "strategy-building",
  "strategy-analysis",
  "portfolio-building",
  "portfolio-analysis",
  "portfolio-trading-analysis",
];
// WorkBuddy owns Quandora authorization: it registers its own OAuth client,
// receives the workbuddy:// callback and stores the grant. The installer never
// loads WorkBuddy application modules or touches its credential store.
const MCP_SERVER_NAME = "quandora";
const PROTECTED_PROBE = "get_factor_mining_status";

class SafeError extends Error {
  constructor(message, code = "installation_failed", remediation = DEFAULT_REMEDIATION) {
    super(message);
    this.code = code;
    this.remediation = remediation;
  }
}

function fail(message, code, remediation) {
  throw new SafeError(message, code, remediation);
}

function requireString(value, label) {
  if (typeof value !== "string" || value.trim() === "") {
    fail(`${label} is missing.`);
  }
  return value.trim();
}

function readJson(filePath, label) {
  try {
    return JSON.parse(fs.readFileSync(filePath, "utf8").replace(/^\uFEFF/, ""));
  } catch {
    fail(`${label} is missing or invalid.`);
  }
}

function realpath(filePath, label) {
  try {
    return fs.realpathSync.native(filePath);
  } catch {
    fail(`${label} is missing.`);
  }
}

function samePath(left, right) {
  return path.resolve(left).toLowerCase() === path.resolve(right).toLowerCase();
}

function isInside(parent, child) {
  const relative = path.relative(parent, child);
  return relative !== "" && relative !== ".." && !relative.startsWith(`..${path.sep}`) && !path.isAbsolute(relative);
}

function emit(payload) {
  process.stdout.write(`${JSON.stringify(payload)}\n`);
}

// Windows environment names are case-insensitive, but a copied process.env is a
// plain object that keeps each name's original spelling.
function envKey(env, name) {
  return Object.keys(env).find((key) => key.toUpperCase() === name.toUpperCase());
}

function deleteEnv(env, name) {
  for (const key of Object.keys(env)) {
    if (key.toUpperCase() === name.toUpperCase()) delete env[key];
  }
}

function setEnv(env, name, value) {
  deleteEnv(env, name);
  env[name] = value;
}

function createCliEnv(configRoot, bundledGitDirectory) {
  const env = { ...process.env };
  for (const key of [...AGENT_ROUTING_ENV_KEYS, ...AGENT_RUNTIME_ENV_KEYS]) deleteEnv(env, key);
  setEnv(env, "ELECTRON_RUN_AS_NODE", "1");
  // WorkBuddy for Windows ships only the lite CLI bundle; WorkBuddy selects it
  // the same way when it starts its own CLI processes.
  setEnv(env, "CODEBUDDY_FORCE_LITE_WB_BUNDLE", "1");
  setEnv(env, "CODEBUDDY_CONFIG_DIR", configRoot);
  setEnv(env, "WORKBUDDY_CONFIG_DIR", configRoot);
  setEnv(env, "NO_COLOR", "1");
  // The plugin manager clones the marketplace with git from PATH. Prefer the Git
  // that ships inside the verified WorkBuddy application over any other on PATH.
  if (bundledGitDirectory) {
    const pathKey = envKey(env, "PATH") || "Path";
    const current = env[pathKey] || "";
    deleteEnv(env, "PATH");
    env[pathKey] = current ? `${bundledGitDirectory}${path.delimiter}${current}` : bundledGitDirectory;
  }
  return env;
}

function pluginArgs(...args) {
  return ["plugin", ...args, "--", "--print"];
}

function remainingTimeout(startedAt, maximumMs, label) {
  const remaining = INSTALL_TIMEOUT_MS - (Date.now() - startedAt);
  if (remaining <= 0) fail(`${label} could not start before the installer deadline.`);
  return Math.min(maximumMs, remaining);
}

function terminateTree(child) {
  // child.kill() would stop only the CLI process, not the git processes it starts.
  const taskkill = path.join(process.env.SystemRoot || "C:\\Windows", "System32", "taskkill.exe");
  try {
    spawn(taskkill, ["/PID", String(child.pid), "/T", "/F"], {
      shell: false,
      stdio: "ignore",
      windowsHide: true,
    }).on("error", () => child.kill());
  } catch {
    child.kill();
  }
}

async function runProcess(command, args, options) {
  const {
    label,
    timeoutMs,
    env = process.env,
    failureCode = "process_failed",
    remediation = DEFAULT_REMEDIATION,
  } = options;
  return new Promise((resolve, reject) => {
    let settled = false;
    let timedOut = false;
    let oversized = false;
    let terminated = false;
    let stdout = Buffer.alloc(0);
    let stderr = Buffer.alloc(0);
    let timeout;

    const child = spawn(command, args, {
      env,
      shell: false,
      stdio: ["ignore", "pipe", "pipe"],
      windowsHide: true,
    });

    const finish = (error, result) => {
      if (settled) return;
      settled = true;
      clearTimeout(timeout);
      if (error) reject(error);
      else resolve(result);
    };

    const terminate = () => {
      if (terminated) return;
      terminated = true;
      terminateTree(child);
    };

    const append = (current, chunk) => {
      if (current.length + chunk.length > OUTPUT_LIMIT_BYTES) {
        oversized = true;
        terminate();
        return current;
      }
      return Buffer.concat([current, chunk]);
    };

    child.stdout.on("data", (chunk) => {
      stdout = append(stdout, chunk);
    });
    child.stderr.on("data", (chunk) => {
      stderr = append(stderr, chunk);
    });
    child.on("error", () => {
      finish(new SafeError(`${label} could not be started.`, failureCode, remediation));
    });
    child.on("close", (code, signal) => {
      if (timedOut) {
        const outputState = stdout.length === 0 && stderr.length === 0
          ? " without producing output"
          : "";
        finish(new SafeError(`${label} timed out${outputState}.`, failureCode, remediation));
        return;
      }
      if (oversized) {
        finish(new SafeError(`${label} returned too much output.`, failureCode, remediation));
        return;
      }
      finish(null, {
        code,
        signal,
        stdout: stdout.toString("utf8"),
        stderr: stderr.toString("utf8"),
      });
    });

    timeout = setTimeout(() => {
      timedOut = true;
      terminate();
    }, timeoutMs);
  });
}

async function requireSuccess(command, args, options) {
  const result = await runProcess(command, args, options);
  if (result.code !== 0) {
    fail(
      `${options.label} failed.`,
      options.exitFailureCode || "process_failed",
      options.remediation || DEFAULT_REMEDIATION,
    );
  }
  return result.stdout;
}

function cliRunner(runtime, cli, env) {
  return (args, options) => requireSuccess(runtime, [cli, ...args], {
    ...options,
    env,
    failureCode: "cli_unhealthy",
    exitFailureCode: options.exitFailureCode || "cli_operation_failed",
    remediation: CLI_REMEDIATION,
  });
}

function validateMarketplace(marketplace, configRoot) {
  if (
    marketplace?.type !== "github" ||
    marketplace?.source?.source !== "github" ||
    marketplace?.source?.repo !== MARKETPLACE_REPOSITORY
  ) {
    fail("The Quandora marketplace name is already assigned to another source.");
  }
  const marketplaceRoot = realpath(
    requireString(marketplace.installLocation, "Quandora marketplace path"),
    "Quandora marketplace path",
  );
  const expectedMarketplaceRoot = realpath(
    path.join(configRoot, "plugins", "marketplaces", MARKETPLACE_NAME),
    "Quandora marketplace path",
  );
  if (!samePath(marketplaceRoot, expectedMarketplaceRoot)) {
    fail("The Quandora marketplace is outside WorkBuddy's managed marketplace directory.");
  }
  const manifest = readJson(
    path.join(marketplaceRoot, ".codebuddy-plugin", "marketplace.json"),
    "Quandora marketplace manifest",
  );
  const entries = manifest?.plugins;
  if (!Array.isArray(entries)) fail("The Quandora marketplace manifest is invalid.");
  const plugin = entries.find((entry) => entry?.name === PLUGIN_NAME);
  const version = requireString(plugin?.version, "Quandora marketplace version");
  if (
    manifest?.name !== MARKETPLACE_NAME ||
    manifest?.version !== version ||
    !/^[0-9A-Za-z][0-9A-Za-z.+-]{0,63}$/.test(version) ||
    plugin?.source !== "./plugins/quandora"
  ) {
    fail("The Quandora marketplace package declaration is invalid.");
  }
  return version;
}

function parsePluginList(stdout) {
  let payload;
  try {
    payload = JSON.parse(stdout);
  } catch {
    fail("WorkBuddy returned an invalid plugin inventory.");
  }
  if (!Array.isArray(payload)) fail("WorkBuddy returned an invalid plugin inventory.");
  return payload;
}

function selectUserPlugin(entries) {
  const matches = entries.filter(
    (entry) => entry?.id === PLUGIN_ID && entry?.scope === "user",
  );
  if (matches.length > 1) fail("WorkBuddy returned duplicate user-scoped Quandora plugins.");
  return matches[0];
}

function requiredRuntimeFiles(pluginRoot) {
  return [
    path.join(pluginRoot, "plugin.json"),
    path.join(pluginRoot, ".codebuddy-plugin", "plugin.json"),
    path.join(pluginRoot, "mcp.json"),
    ...EXPECTED_SKILLS.map((skill) => path.join(pluginRoot, "skills", skill, "SKILL.md")),
  ];
}

function hasRequiredPackageFiles(entry, configRoot) {
  if (typeof entry?.installPath !== "string" || entry.installPath.trim() === "") return false;
  try {
    const pluginRoot = fs.realpathSync.native(entry.installPath);
    const pluginCache = fs.realpathSync.native(path.join(configRoot, "plugins", "cache"));
    if (!isInside(pluginCache, pluginRoot)) return false;
    return requiredRuntimeFiles(pluginRoot).every((filePath) => fs.statSync(filePath).isFile());
  } catch {
    return false;
  }
}

function validateInstalledPlugin(entry, configRoot, marketplaceVersion) {
  if (!entry || entry.enabled !== true) fail("Quandora is not enabled for the WorkBuddy user.");
  if (entry.version !== marketplaceVersion) {
    fail("The installed Quandora version does not match the marketplace.");
  }

  const pluginRoot = realpath(requireString(entry.installPath, "Quandora install path"), "Quandora install path");
  const pluginCache = realpath(path.join(configRoot, "plugins", "cache"), "WorkBuddy plugin cache");
  if (!isInside(pluginCache, pluginRoot)) {
    fail("Quandora is not installed inside WorkBuddy's managed plugin cache.");
  }
  for (const filePath of requiredRuntimeFiles(pluginRoot)) {
    try {
      if (!fs.statSync(filePath).isFile()) fail("The installed Quandora package is incomplete.");
    } catch (error) {
      if (error instanceof SafeError) throw error;
      fail("The installed Quandora package is incomplete.");
    }
  }

  const manifest = readJson(
    path.join(pluginRoot, ".codebuddy-plugin", "plugin.json"),
    "Installed Quandora plugin manifest",
  );
  if (manifest.name !== PLUGIN_NAME || manifest.version !== marketplaceVersion) {
    fail("The installed Quandora plugin identity is invalid.");
  }
  const agentManifest = readJson(
    path.join(pluginRoot, "plugin.json"),
    "Installed Quandora Agent Plugins manifest",
  );
  if (
    agentManifest.$schema !== AGENT_PLUGIN_SCHEMA ||
    agentManifest.name !== PLUGIN_NAME ||
    agentManifest.version !== marketplaceVersion
  ) {
    fail("The installed Quandora plugin identity is invalid.");
  }
  const mcp = readJson(path.join(pluginRoot, "mcp.json"), "Installed Quandora MCP manifest");
  if (
    mcp?.$schema !== AGENT_MCP_SCHEMA ||
    mcp?.mcpServers?.quandora?.type !== "streamable-http" ||
    mcp?.mcpServers?.quandora?.url !== MCP_URL
  ) {
    fail("The installed Quandora MCP declaration is invalid.");
  }
  return pluginRoot;
}

function bundledGit(appRoot) {
  const directory = path.join(appRoot, "resources", "vendor", "PortableGit", "cmd");
  try {
    return fs.statSync(path.join(directory, "git.exe")).isFile() ? directory : undefined;
  } catch {
    return undefined;
  }
}

async function main() {
  const startedAt = Date.now();
  if (process.platform !== "win32") fail("This installer supports Windows only.");
  const [appRootArgument, configRootArgument] = process.argv.slice(2);
  const appRoot = realpath(
    requireString(appRootArgument, "WorkBuddy application path"),
    "WorkBuddy application",
  );
  const configRoot = realpath(
    requireString(configRootArgument, "WorkBuddy configuration path"),
    "WorkBuddy configuration directory",
  );

  // The bootstrap selected and verified this runtime; it must live in the
  // application directory it passed.
  const runtime = realpath(process.execPath, "Active runtime");
  if (!samePath(path.dirname(runtime), appRoot)) {
    fail("The installer is not running with the selected WorkBuddy application runtime.");
  }

  const cliRoot = path.join(appRoot, "resources", "app.asar.unpacked", "cli");
  const product = readJson(path.join(cliRoot, "product.json"), "WorkBuddy product configuration");
  const edition = SUPPORTED_EDITIONS.get(product?.darwinBundleIdentifier);
  if (!edition) fail("The application identity is not a supported WorkBuddy edition.");

  const cli = realpath(path.join(cliRoot, "bin", "codebuddy"), "WorkBuddy bundled CLI");
  const runCli = cliRunner(runtime, cli, createCliEnv(configRoot, bundledGit(appRoot)));
  await runCli(pluginArgs("marketplace", "list"), {
    label: "WorkBuddy marketplace health check",
    timeoutMs: CLI_HEALTH_TIMEOUT_MS,
    exitFailureCode: "cli_unhealthy",
  });
  emit({ status: "progress", step: "host_verified" });

  const knownMarketplacesPath = path.join(configRoot, "plugins", "known_marketplaces.json");
  let knownMarketplaces = readJson(knownMarketplacesPath, "WorkBuddy marketplace registry");
  const existingMarketplace = knownMarketplaces[MARKETPLACE_NAME];
  if (existingMarketplace) {
    validateMarketplace(existingMarketplace, configRoot);
    await runCli(pluginArgs("marketplace", "update", MARKETPLACE_NAME), {
      label: "Quandora marketplace refresh",
      timeoutMs: remainingTimeout(startedAt, CLI_TIMEOUT_MS, "Quandora marketplace refresh"),
    });
  } else {
    await runCli(pluginArgs("marketplace", "add", MARKETPLACE_REPOSITORY, "--name", MARKETPLACE_NAME), {
      label: "Quandora marketplace installation",
      timeoutMs: remainingTimeout(startedAt, CLI_TIMEOUT_MS, "Quandora marketplace installation"),
    });
  }
  knownMarketplaces = readJson(knownMarketplacesPath, "WorkBuddy marketplace registry");
  const marketplaceVersion = validateMarketplace(
    knownMarketplaces[MARKETPLACE_NAME],
    configRoot,
  );
  emit({ status: "progress", step: "marketplace_ready" });

  const listPlugins = async () => parsePluginList(
    await runCli(pluginArgs("list", "--json"), {
      label: "WorkBuddy plugin inventory",
      timeoutMs: remainingTimeout(startedAt, CLI_TIMEOUT_MS, "WorkBuddy plugin inventory"),
    }),
  );
  let plugin = selectUserPlugin(await listPlugins());
  if (!plugin) {
    await runCli(pluginArgs("install", PLUGIN_ID, "--scope", "user"), {
      label: "Quandora plugin installation",
      timeoutMs: remainingTimeout(startedAt, CLI_TIMEOUT_MS, "Quandora plugin installation"),
    });
  } else if (plugin.version !== marketplaceVersion || !hasRequiredPackageFiles(plugin, configRoot)) {
    await runCli(pluginArgs("update", PLUGIN_ID, "--scope", "user"), {
      label: "Quandora plugin update",
      timeoutMs: remainingTimeout(startedAt, CLI_TIMEOUT_MS, "Quandora plugin update"),
    });
  }

  plugin = selectUserPlugin(await listPlugins());
  if (!plugin) fail("Quandora was not installed for the WorkBuddy user.");
  if (!hasRequiredPackageFiles(plugin, configRoot)) {
    fail("The installed preview package cannot be replaced safely while WorkBuddy is using it.");
  }
  if (plugin.enabled !== true) {
    await runCli(pluginArgs("enable", PLUGIN_ID, "--scope", "user"), {
      label: "Quandora plugin enablement",
      timeoutMs: remainingTimeout(startedAt, CLI_TIMEOUT_MS, "Quandora plugin enablement"),
    });
    plugin = selectUserPlugin(await listPlugins());
  }

  validateInstalledPlugin(plugin, configRoot, marketplaceVersion);
  emit({ status: "progress", step: "plugin_ready" });

  // Authorization and the protected probe happen afterwards through WorkBuddy's
  // own Quandora MCP connection; see agent-install-guide/workbuddy-cn.md.
  emit({
    status: "installed",
    installed: true,
    enabled: true,
    plugin: PLUGIN_ID,
    scope: "user",
    version: plugin.version,
    edition,
    mcpServer: MCP_SERVER_NAME,
    authorization: "workbuddy_native",
    protectedProbe: PROTECTED_PROBE,
  });
}

main().catch((error) => {
  const failure = error instanceof SafeError
    ? error
    : new SafeError("The WorkBuddy installation failed safely.");
  process.stderr.write(
    `${JSON.stringify({
      status: "failed",
      code: failure.code,
      message: failure.message,
      remediation: failure.remediation,
    })}\n`,
  );
  process.exitCode = 69;
});
