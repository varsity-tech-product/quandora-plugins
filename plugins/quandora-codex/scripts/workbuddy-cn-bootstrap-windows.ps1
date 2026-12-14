# Quandora installer bootstrap for local WorkBuddy Agent tasks on Windows.
# Runs under the system Windows PowerShell 5.1 and uses only its built-in commands.

Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

# WorkBuddy China (product "WorkBuddy") and WorkBuddy AI (product "WorkBuddy AI")
# are Authenticode-signed by the same Tencent entity; the registration number is
# the company's unified social credit code, which survives certificate renewal.
$SignerOrganization = 'Tencent Technology (Shenzhen) Company Limited'
$SignerRegistrationNumber = '9144030071526726XG'
$ScriptBaseDefault = 'https://raw.githubusercontent.com/varsity-tech-product/quandora-plugins/main/plugins/quandora/scripts'
$InstallerSha256 = 'd1c9a4875919e34d9f417a18cda1d174fb94ac6092c48076257bf73580a0d545'
$MaxScriptBytes = 1048576
$InstallerTimeoutMs = 10 * 60 * 1000

function Stop-Bootstrap {
    param([string]$Code, [string]$Message, [string]$Remediation)
    $payload = [ordered]@{
        status = 'failed'
        code = $Code
        message = $Message
        remediation = $Remediation
    }
    [Console]::Error.WriteLine(($payload | ConvertTo-Json -Compress))
    exit 69
}

function Get-CanonicalDirectory {
    param([string]$Path)
    if ([string]::IsNullOrWhiteSpace($Path)) { return $null }
    try {
        $item = Get-Item -LiteralPath $Path -Force -ErrorAction Stop
    }
    catch {
        return $null
    }
    if (-not $item.PSIsContainer) { return $null }
    return $item.FullName.TrimEnd('\')
}

function Test-WorkBuddyBinary {
    param([string]$Path)
    try {
        $signature = Get-AuthenticodeSignature -LiteralPath $Path -ErrorAction Stop
    }
    catch {
        return $false
    }
    if ($signature.Status -ne [System.Management.Automation.SignatureStatus]::Valid) { return $false }
    if ($null -eq $signature.SignerCertificate) { return $false }
    $flags = [System.Security.Cryptography.X509Certificates.X500DistinguishedNameFlags]::UseNewLines
    $fields = $signature.SignerCertificate.SubjectName.Decode($flags) -split "`r?`n"
    if ($fields -notcontains "O=$SignerOrganization") { return $false }
    if ($fields -notcontains "SERIALNUMBER=$SignerRegistrationNumber") { return $false }
    $productName = (Get-Item -LiteralPath $Path).VersionInfo.ProductName
    return ($productName -eq 'WorkBuddy' -or $productName -eq 'WorkBuddy AI')
}

# The Electron runtime of one installed WorkBuddy version, or $null.
function Get-WorkBuddyRuntime {
    param([string]$AppRoot)
    $directory = Get-CanonicalDirectory $AppRoot
    if ($null -eq $directory) { return $null }
    $runtimes = @(Get-ChildItem -LiteralPath $directory -Filter '*-app.exe' -File -ErrorAction SilentlyContinue)
    if ($runtimes.Count -ne 1) { return $null }
    $runtime = $runtimes[0].FullName
    if (-not (Test-WorkBuddyBinary $runtime)) { return $null }
    return $runtime
}

# The WorkBuddy application that launched this Agent task, from the resources
# location it passes to its Agent shell. Empty when absent or invalid.
function Get-HostAppRoot {
    $resources = Get-CanonicalDirectory $env:WORKBUDDY_RESOURCES_PATH
    if ($null -eq $resources) { return $null }
    if ((Split-Path -Leaf $resources) -ne 'resources') { return $null }
    $appRoot = Split-Path -Parent $resources
    if ($null -eq (Get-WorkBuddyRuntime $appRoot)) { return $null }
    return $appRoot
}

function Get-InstallRoots {
    $roots = New-Object System.Collections.Generic.List[string]
    $uninstallKeys = @(
        'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*',
        'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*'
    )
    foreach ($entry in @(Get-ItemProperty -Path $uninstallKeys -ErrorAction SilentlyContinue)) {
        $names = @($entry.PSObject.Properties.Name)
        if ($names -notcontains 'DisplayName' -or $names -notcontains 'Publisher' -or $names -notcontains 'DisplayIcon') { continue }
        if ([string]$entry.Publisher -ne $SignerOrganization) { continue }
        if (-not ([string]$entry.DisplayName).StartsWith('WorkBuddy', [StringComparison]::Ordinal)) { continue }
        $icon = ([string]$entry.DisplayIcon) -replace ',-?[0-9]+$', ''
        $icon = $icon.Trim().Trim('"')
        if ($icon) { $roots.Add((Split-Path -Parent $icon)) }
    }
    foreach ($base in @((Join-Path $env:LOCALAPPDATA 'Programs'), $env:ProgramFiles)) {
        if ([string]::IsNullOrWhiteSpace($base)) { continue }
        foreach ($name in @('WorkBuddy', 'WorkBuddy AI')) {
            $roots.Add((Join-Path $base $name))
        }
    }
    return $roots
}

# Version directories of one installation, the launcher's active version first.
function Get-VersionDirectories {
    param([string]$InstallRoot)
    $versions = Join-Path $InstallRoot 'versions'
    if ($null -eq (Get-CanonicalDirectory $versions)) { return @() }
    $ordered = New-Object System.Collections.Generic.List[string]
    $record = Join-Path $InstallRoot 'activation.record'
    if (Test-Path -LiteralPath $record -PathType Leaf) {
        $lines = @(Get-Content -LiteralPath $record -TotalCount 8 -ErrorAction SilentlyContinue)
        if ($lines.Count -ge 4 -and $lines[3] -match '^[0-9][0-9A-Za-z.+-]{0,63}$') {
            $ordered.Add((Join-Path $versions $lines[3]))
        }
    }
    $others = @(Get-ChildItem -LiteralPath $versions -Directory -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -match '^[0-9]+(\.[0-9]+){1,3}$' } |
        Sort-Object -Descending -Property @{ Expression = { [version]$_.Name } })
    foreach ($directory in $others) { $ordered.Add($directory.FullName) }
    return $ordered
}

function Resolve-WorkBuddyApp {
    if (-not [string]::IsNullOrWhiteSpace($env:QUANDORA_WORKBUDDY_APP)) {
        $selected = Get-CanonicalDirectory $env:QUANDORA_WORKBUDDY_APP
        if ($null -eq $selected -or $null -eq (Get-WorkBuddyRuntime $selected)) {
            Stop-Bootstrap 'invalid_host' 'The selected directory is not a valid signed WorkBuddy application.' 'Install or update WorkBuddy through its official download page and retry in a new local Agent task.'
        }
        return $selected
    }

    $hostApp = Get-HostAppRoot
    if ($null -ne $hostApp) { return $hostApp }

    foreach ($installRoot in Get-InstallRoots) {
        foreach ($candidate in Get-VersionDirectories $installRoot) {
            $resolved = Get-CanonicalDirectory $candidate
            if ($null -ne $resolved -and $null -ne (Get-WorkBuddyRuntime $resolved)) {
                return $resolved
            }
        }
    }

    Stop-Bootstrap 'host_update_required' 'A signed local WorkBuddy application could not be found.' 'Install WorkBuddy for Windows (China edition: https://www.codebuddy.cn/work/) or WorkBuddy AI, sign in, and retry in a new local Agent task.'
}

function Resolve-ConfigRoot {
    param([string]$AppRoot)
    $candidate = $null
    if (-not [string]::IsNullOrWhiteSpace($env:WORKBUDDY_CONFIG_DIR) -and (Get-HostAppRoot) -eq $AppRoot) {
        $candidate = $env:WORKBUDDY_CONFIG_DIR
    }
    elseif (-not [string]::IsNullOrWhiteSpace($env:CODEBUDDY_CONFIG_DIR)) {
        $candidate = $env:CODEBUDDY_CONFIG_DIR
    }
    else {
        # Each edition names its data folder in its bundled CLI product file.
        $folder = '.workbuddy'
        try {
            $productFile = Join-Path $AppRoot 'resources\app.asar.unpacked\cli\product.json'
            $product = Get-Content -LiteralPath $productFile -Raw -Encoding UTF8 | ConvertFrom-Json
            if ([string]$product.dataFolderName -match '^\.[A-Za-z0-9][A-Za-z0-9-]{0,63}$') {
                $folder = [string]$product.dataFolderName
            }
        }
        catch {
        }
        $candidate = Join-Path $env:USERPROFILE $folder
    }
    $resolved = Get-CanonicalDirectory $candidate
    if ($null -eq $resolved) {
        Stop-Bootstrap 'host_login_required' 'The active WorkBuddy configuration is unavailable.' 'Sign in to the local WorkBuddy application, start a new Agent task, and retry the same installation prompt.'
    }
    return $resolved
}

function Save-ReviewedScript {
    param([string]$Url, [string]$Destination, [string]$ExpectedSha256)
    try {
        Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile $Destination -TimeoutSec 120
    }
    catch {
        Stop-Bootstrap 'download_failed' 'A reviewed Quandora installer component could not be downloaded.' 'Check access to raw.githubusercontent.com, then retry once after the failed process has exited.'
    }
    $length = (Get-Item -LiteralPath $Destination).Length
    if ($length -le 0 -or $length -gt $MaxScriptBytes) {
        Stop-Bootstrap 'integrity_failed' 'A downloaded Quandora installer component has an invalid size.' 'Stop without executing it and retry only after the production repository is verified.'
    }
    $actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $Destination).Hash.ToLowerInvariant()
    if ($actual -ne $ExpectedSha256) {
        Stop-Bootstrap 'integrity_failed' 'A downloaded Quandora installer component failed its SHA-256 check.' 'Stop without executing it and retry only after the production repository is verified.'
    }
}

# Quote one argument for the Windows command line (CommandLineToArgvW rules).
function ConvertTo-ProcessArgument {
    param([string]$Value)
    if ($Value.Length -gt 0 -and $Value -notmatch '[\s"]') { return $Value }
    $backslash = [char]92
    $builder = New-Object System.Text.StringBuilder
    [void]$builder.Append('"')
    $pending = 0
    foreach ($character in $Value.ToCharArray()) {
        if ($character -eq $backslash) {
            $pending++
            continue
        }
        if ($character -eq '"') {
            [void]$builder.Append($backslash, 2 * $pending + 1)
        }
        elseif ($pending -gt 0) {
            [void]$builder.Append($backslash, $pending)
        }
        [void]$builder.Append($character)
        $pending = 0
    }
    if ($pending -gt 0) { [void]$builder.Append($backslash, 2 * $pending) }
    [void]$builder.Append('"')
    return $builder.ToString()
}

if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) {
    Stop-Bootstrap 'unsupported_host' 'This Quandora installer supports local Windows WorkBuddy Agent tasks only.' 'Install Quandora from WorkBuddy plugin settings, or open the installation prompt in WorkBuddy on a supported computer.'
}
if ($PSVersionTable.PSVersion.Major -lt 5) {
    Stop-Bootstrap 'host_update_required' 'Windows PowerShell 5.1 is unavailable.' 'Update Windows through its official update flow, then retry in a new local Agent task.'
}
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

$appRoot = Resolve-WorkBuddyApp
$configRoot = Resolve-ConfigRoot $appRoot
$runtime = Get-WorkBuddyRuntime $appRoot
$cli = Join-Path $appRoot 'resources\app.asar.unpacked\cli\bin\codebuddy'
$product = Join-Path $appRoot 'resources\app.asar.unpacked\cli\product.json'
if ($null -eq $runtime -or -not (Test-Path -LiteralPath $cli -PathType Leaf) -or -not (Test-Path -LiteralPath $product -PathType Leaf)) {
    Stop-Bootstrap 'host_layout_unsupported' 'This WorkBuddy build does not expose the bundled runtime and plugin manager this installer uses.' 'Install Quandora from WorkBuddy plugin settings instead, then complete WorkBuddy authorization.'
}

$scriptDirectory = Get-CanonicalDirectory $PSScriptRoot
if ($null -eq $scriptDirectory) {
    Stop-Bootstrap 'invalid_bootstrap' 'The reviewed Quandora bootstrap directory is unavailable.' 'Download the bootstrap again through the canonical installation guide.'
}
$installer = Join-Path $scriptDirectory 'workbuddy-cn-install-windows.js'
$scriptBase = $ScriptBaseDefault
if (-not [string]::IsNullOrWhiteSpace($env:QUANDORA_WORKBUDDY_SCRIPT_BASE_URL)) {
    $scriptBase = $env:QUANDORA_WORKBUDDY_SCRIPT_BASE_URL
}
if (-not $scriptBase.StartsWith('https://', [StringComparison]::Ordinal)) {
    Stop-Bootstrap 'invalid_source' 'The Quandora installer source must use HTTPS.' 'Use the canonical production installation guide without changing its source.'
}
$scriptBase = $scriptBase.TrimEnd('/')

Save-ReviewedScript "$scriptBase/workbuddy-cn-install-windows.js" $installer $InstallerSha256

# Run the installer with the verified WorkBuddy runtime acting as Node.js. The
# variable is set on this bootstrap process, which the installer inherits. Never read
# ProcessStartInfo.EnvironmentVariables: WorkBuddy's PowerShell tool can pass both
# Path and PATH, and .NET Framework's case-insensitive copy of the environment then
# comes back null.
$env:ELECTRON_RUN_AS_NODE = '1'
$startInfo = New-Object System.Diagnostics.ProcessStartInfo
$startInfo.FileName = $runtime
$startInfo.Arguments = (@($installer, $appRoot, $configRoot) | ForEach-Object { ConvertTo-ProcessArgument $_ }) -join ' '
$startInfo.UseShellExecute = $false
$startInfo.CreateNoWindow = $true
$startInfo.RedirectStandardOutput = $true
$startInfo.RedirectStandardError = $true
$startInfo.StandardOutputEncoding = New-Object System.Text.UTF8Encoding($false)
$startInfo.StandardErrorEncoding = New-Object System.Text.UTF8Encoding($false)
$exitCode = 69
try {
    try {
        $process = [System.Diagnostics.Process]::Start($startInfo)
    }
    catch {
        Stop-Bootstrap 'installer_start_failed' 'The WorkBuddy runtime could not start the Quandora installer.' 'Close this task, restart WorkBuddy, and paste the same installation prompt once in a new local Agent task.'
    }
    $stdout = $process.StandardOutput.ReadToEndAsync()
    $stderr = $process.StandardError.ReadToEndAsync()
    if (-not $process.WaitForExit($InstallerTimeoutMs)) {
        & (Join-Path $env:SystemRoot 'System32\taskkill.exe') /PID $process.Id /T /F *> $null
        $process.WaitForExit()
        Stop-Bootstrap 'installer_timeout' 'The Quandora installer did not finish in time.' 'Stop without retrying and report this safe failure.'
    }
    $process.WaitForExit()
    [Console]::Out.Write($stdout.Result)
    [Console]::Error.Write($stderr.Result)
    $exitCode = $process.ExitCode
}
finally {
    Remove-Item -LiteralPath $installer -Force -ErrorAction SilentlyContinue
}
exit $exitCode
