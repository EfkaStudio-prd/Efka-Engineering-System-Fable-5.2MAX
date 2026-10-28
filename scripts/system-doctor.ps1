<#
.SYNOPSIS
  Production-readiness doctor for the Efka Engineering System on this laptop.
.DESCRIPTION
  Read-only. Checks the toolchain, Qoder plugins, skills, MCP configuration,
  WSL/9Router runtime, and project hygiene, then prints a status table.
  Exit code 0 = no FAIL, 1 = at least one FAIL (usable in automation).
  Re-run it after every IDE update, Node upgrade, or 9Router version change.
.USAGE
  powershell -ExecutionPolicy Bypass -File .\scripts\system-doctor.ps1
  powershell -ExecutionPolicy Bypass -File .\scripts\system-doctor.ps1 -Json
  powershell -ExecutionPolicy Bypass -File .\scripts\system-doctor.ps1 -SkipWsl
#>
[CmdletBinding()]
param(
    [switch]$Json,
    [switch]$SkipWsl,
    [string]$HubRoot = 'C:\Efka Engineering System',
    [string]$QoderRoot = "$env:USERPROFILE\.qoder",
    [string]$Distro = 'Ubuntu-24.04'
)

$ErrorActionPreference = 'Continue'
$results = New-Object System.Collections.ArrayList

function Add-Result {
    param([string]$Area, [string]$Item, [string]$Status, [string]$Detail)
    [void]$results.Add([pscustomobject]@{ Area = $Area; Item = $Item; Status = $Status; Detail = $Detail })
}

function Convert-ToWslPath([string]$WinPath) {
    $drv = $WinPath.Substring(0, 1).ToLowerInvariant()
    return "/mnt/$drv" + ($WinPath.Substring(2).Replace('\', '/'))
}

# ---------- 1. Toolchain ----------
$required = @{ git = 'git'; node = 'node'; npm = 'npm'; python = 'python'; uv = 'uv' }
# Command plus fallback paths: winget/MSIX installs only reach PATH after a shell restart.
$optional = [ordered]@{
    dotnet = @('dotnet')
    java   = @('java')
    code   = @('code')
    pwsh   = @('pwsh', (Join-Path $env:LOCALAPPDATA 'Microsoft\WindowsApps\pwsh.exe'), (Join-Path $env:ProgramFiles 'PowerShell\7\pwsh.exe'))
    jq     = @('jq') + @(Get-ChildItem (Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Packages') -Filter 'jq.exe' -Recurse -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName })
}
foreach ($k in $required.Keys) {
    $c = Get-Command $required[$k] -ErrorAction SilentlyContinue
    if ($c) {
        $ver = switch ($k) {
            'git'    { (& git --version) }
            'node'   { (& node --version) }
            'npm'    { ((& npm --version) -join ' ') }
            'python' { ((& python --version) -join ' ') }
            'uv'     { ((& uv --version) -join ' ') }
        }
        Add-Result 'toolchain' $k 'OK' $ver
    }
    else { Add-Result 'toolchain' $k 'FAIL' 'not on PATH' }
}
foreach ($k in $optional.Keys) {
    $found = $null
    foreach ($cand in $optional[$k]) {
        if (-not $cand) { continue }
        $cmd = Get-Command $cand -ErrorAction SilentlyContinue
        if ($cmd) { $found = $cmd.Source; break }
        if (Test-Path -LiteralPath $cand) { $found = $cand; break }
    }
    if ($found) {
        $ver = ''
        if ($k -eq 'pwsh') { $ver = (& $found -NoProfile -Command '$PSVersionTable.PSVersion.ToString()' 2>$null) }
        elseif ($k -eq 'jq') { $ver = (& $found --version 2>$null) }
        $detail = if ($ver) { "$found ($ver)" } else { $found }
        Add-Result 'toolchain' $k 'OK' $detail
    }
    else {
        # pwsh and jq are part of the documented toolchain (docs/07), so a miss is a WARN.
        $st = if ($k -in @('pwsh', 'jq')) { 'WARN' } else { 'INFO' }
        Add-Result 'toolchain' $k $st 'not found (see docs/07-toolchain.md)'
    }
}

# ---------- 2. Qoder plugins ----------
$plugFile = Join-Path $QoderRoot 'plugins\installed_plugins_v2.json'
if (Test-Path -LiteralPath $plugFile) {
    try {
        $plugins = (Get-Content -LiteralPath $plugFile -Raw | ConvertFrom-Json).plugins
        foreach ($p in $plugins.PSObject.Properties) {
            $entry = $p.Value | Select-Object -First 1
            $st = if ($entry.enabled) { 'OK' } else { 'WARN' }
            Add-Result 'plugin' $p.Name $st ("v{0} scope={1}" -f $entry.version, $entry.scope)
        }
    }
    catch { Add-Result 'plugin' 'installed_plugins_v2.json' 'FAIL' "parse error: $_" }
}
else { Add-Result 'plugin' 'installed_plugins_v2.json' 'FAIL' 'missing - Qoder profile not found?' }

# ---------- 3. Skills ----------
$skillRoots = @{
    'user'   = (Join-Path $QoderRoot 'skills')
    'agents' = "$env:USERPROFILE\.agents\skills"
    'plugin' = (Join-Path $QoderRoot 'plugins\cache')
}
foreach ($r in $skillRoots.Keys) {
    $path = $skillRoots[$r]
    if (-not (Test-Path -LiteralPath $path)) {
        $st = if ($r -eq 'user') { 'WARN' } else { 'INFO' }
        Add-Result 'skill' "$r skills" $st "$path does not exist"
        continue
    }
    $found = @(Get-ChildItem -LiteralPath $path -Recurse -Filter 'SKILL.md' -ErrorAction SilentlyContinue)
    $names = ($found | ForEach-Object { $_.Directory.Name } | Sort-Object -Unique) -join ', '
    $status = if ($found.Count -eq 0) { 'WARN' } else { 'OK' }
    Add-Result 'skill' "$r skills" $status ("{0}: {1}" -f $found.Count, $names)
}

# ---------- 4. MCP configuration ----------
$mcpFile = Join-Path $QoderRoot 'mcp.json'
if (Test-Path -LiteralPath $mcpFile) {
    try {
        $servers = (Get-Content -LiteralPath $mcpFile -Raw | ConvertFrom-Json).mcpServers
        $names = @($servers.PSObject.Properties.Name)
        if ($names.Count -eq 0) {
            Add-Result 'mcp' 'servers' 'INFO' 'none configured'
        }
        foreach ($n in $names) {
            $s = $servers.$n
            $exe = $s.command
            if ($exe -and -not (Test-Path -LiteralPath $exe)) {
                Add-Result 'mcp' $n 'FAIL' "command not found: $exe"
                continue
            }
            $detail = "type=$($s.type) command=$exe"
            if ($exe -and $exe -match 'WinGet\\Packages\\.*node') {
                $detail += ' [fragile: pinned to a winget Node folder; breaks on Node upgrade]'
                Add-Result 'mcp' $n 'WARN' $detail
            }
            else { Add-Result 'mcp' $n 'OK' $detail }
        }
    }
    catch { Add-Result 'mcp' 'mcp.json' 'FAIL' "parse error: $_" }
}
else { Add-Result 'mcp' 'mcp.json' 'INFO' 'no user MCP config yet' }

$authDir = "$env:USERPROFILE\.mcp-auth"
$tokens = @(Get-ChildItem -LiteralPath $authDir -Recurse -Filter '*_tokens.json' -ErrorAction SilentlyContinue)
if ($tokens.Count -gt 0) {
    $newest = ($tokens | Sort-Object LastWriteTime -Descending | Select-Object -First 1)
    $ageDays = [int]((Get-Date) - $newest.LastWriteTime).TotalDays
    $st = if ($ageDays -gt 30) { 'WARN' } else { 'OK' }
    Add-Result 'mcp' 'oauth tokens' $st ("{0} file(s), newest {1} day(s) old" -f $tokens.Count, $ageDays)
}
else { Add-Result 'mcp' 'oauth tokens' 'WARN' 'no cached OAuth tokens - a remote MCP server may never have authorized' }

if (Test-Path -LiteralPath (Join-Path $QoderRoot 'mcp-router.json')) {
    Add-Result 'mcp' 'secrets' 'INFO' 'mcp-router.json holds a live API key and mcp.json holds tokens - never commit or paste these into shared docs'
}

# ---------- 5. WSL + 9Router runtime ----------
if (-not $SkipWsl) {
    $wslCfg = "$env:USERPROFILE\.wslconfig"
    if (Test-Path -LiteralPath $wslCfg) {
        $cfg = [System.IO.File]::ReadAllText($wslCfg)
        foreach ($key in @('vmIdleTimeout=-1', 'instanceIdleTimeout=-1')) {
            if ($cfg -match "(?m)^\s*$([regex]::Escape($key))\s*$") {
                Add-Result 'wsl' $key 'OK' 'present in .wslconfig'
            }
            else {
                Add-Result 'wsl' $key 'FAIL' "missing - the WSL VM will idle-shutdown and take the gateway down. Run C:\9Router_Backup\restore-wslconfig-idle.ps1"
            }
        }
    }
    else { Add-Result 'wsl' '.wslconfig' 'WARN' 'file missing' }

    $task = Get-ScheduledTask -TaskName '9Router Autostart' -ErrorAction SilentlyContinue
    if ($task) { Add-Result 'wsl' '9Router Autostart task' 'OK' "state=$($task.State)" }
    else { Add-Result 'wsl' '9Router Autostart task' 'FAIL' 'not registered - gateway will not start at logon' }

    # Gateway probe (Windows side, through WSL localhost forwarding).
    $code = (& curl.exe --max-time 8 --silent --output NUL --write-out '%{http_code}' http://localhost:20128/) 2>$null
    if ($code -in @('200', '307')) { Add-Result '9router' 'gateway http' 'OK' "HTTP $code" }
    else { Add-Result '9router' 'gateway http' 'WARN' "HTTP '$code' - WSL may simply be stopped (expected when idle by design? run: wsl -d $Distro -- systemctl --user start 9router-podman.service)" }

    # Image pin consistency: live container vs the two script copies.
    $digest = $null
    if ($code -in @('200', '307')) {
        $probe = Join-Path $env:TEMP 'efka-doctor-digest.txt'
        $unixProbe = Convert-ToWslPath $probe
        & wsl.exe -d $Distro -- bash -c "podman inspect --format '{{.ImageDigest}}' 9router > '$unixProbe' 2>&1" | Out-Null
        if (Test-Path -LiteralPath $probe) {
            $digest = ((Get-Content -LiteralPath $probe -Raw) -join '').Trim()
            Remove-Item -LiteralPath $probe -Force -ErrorAction SilentlyContinue
        }
    }
    if ($digest -and $digest -match '^sha256:[0-9a-f]{64}$') {
        Add-Result '9router' 'live image' 'OK' $digest
        $pinPaths = @(
            'C:\Users\Pongo\Documents\Default Project\scripts\9router-podman-run.sh',
            'C:\Users\Pongo\Documents\Default Project\scripts\install-9router-podman.sh',
            'C:\Users\Pongo\Documents\Default Project\scripts\check-9router-podman.sh',
            'C:\Users\Pongo\Documents\Default Project\scripts\update-9router-image.sh',
            'C:\9Router_Backup\files\9router-podman-run.sh',
            'C:\9Router_Backup\files\install-9router-podman.sh',
            'C:\9Router_Backup\files\check-9router-podman.sh'
        )
        foreach ($pp in $pinPaths) {
            $leaf = Split-Path $pp -Leaf
            if (-not (Test-Path -LiteralPath $pp)) { Add-Result '9router' "pin $leaf" 'WARN' "missing $pp"; continue }
            $txt = [System.IO.File]::ReadAllText($pp)
            if ($txt.Contains($digest)) { Add-Result '9router' "pin $leaf" 'OK' 'matches live digest' }
            elseif ($txt -notmatch '@sha256:') {
                # Parameterized by tag (the updater), so it cannot go stale.
                Add-Result '9router' "pin $leaf" 'INFO' 'no digest pinned - takes a tag argument'
            }
            else { Add-Result '9router' "pin $leaf" 'FAIL' 'pins a different digest - running it would downgrade the service; fix with C:\9Router_Backup\sync-default-project.ps1' }
        }
    }
    elseif (-not $SkipWsl) {
        Add-Result '9router' 'live image' 'INFO' 'digest unreadable (gateway stopped?)'
    }
}

# ---------- 6. Project hygiene ----------
$projects = @(
    @{ Path = 'C:\9Router_Backup'; Readme = 'README.md' },
    @{ Path = 'C:\Users\Pongo\Documents\Default Project'; Readme = 'README.md' },
    @{ Path = $HubRoot; Readme = 'README.md' }
)
foreach ($pj in $projects) {
    if (-not (Test-Path -LiteralPath $pj.Path)) { Add-Result 'project' $pj.Path 'FAIL' 'missing'; continue }
    $hasReadme = Test-Path -LiteralPath (Join-Path $pj.Path $pj.Readme)
    $isRepo = Test-Path -LiteralPath (Join-Path $pj.Path '.git')
    $st = if ($hasReadme -and $isRepo) { 'OK' } elseif ($hasReadme) { 'WARN' } else { 'FAIL' }
    $detail = "readme=$hasReadme git=$isRepo"
    if ($hasReadme -and -not $isRepo) { $detail += ' - no version control: git init recommended' }
    Add-Result 'project' (Split-Path $pj.Path -Leaf) $st $detail
}

# ---------- 7. Capacity ----------
$drive = (Get-PSDrive -Name C)
$freeGB = [math]::Round(($drive.Free / 1GB), 1)
$st = if ($freeGB -lt 20) { 'FAIL' } elseif ($freeGB -lt 60) { 'WARN' } else { 'OK' }
Add-Result 'capacity' 'C: free' $st "$freeGB GB free"

# ---------- Output ----------
$counts = @($results) | Group-Object Status -AsHashTable
if (-not $counts) { $counts = @{} }
foreach ($s in @('FAIL', 'WARN', 'OK', 'INFO')) {
    $n = 0
    if ($counts.ContainsKey($s)) { $n = $counts[$s].Count }
    Write-Output ("{0,-5} {1}" -f $s, $n)
}
Write-Output ''
if ($Json) {
    ConvertTo-Json -Input @($results) -Depth 4 | Write-Output
}
else {
    $results | Format-Table -AutoSize Area, Item, Status, Detail | Out-String -Width 220 | Write-Output
}
Write-Output ("Doctor finished: {0} check(s), FAIL={1} WARN={2}" -f $results.Count, $(if ($counts.ContainsKey('FAIL')) { $counts['FAIL'].Count } else { 0 }), $(if ($counts.ContainsKey('WARN')) { $counts['WARN'].Count } else { 0 }))

$failCount = 0
if ($counts.ContainsKey('FAIL')) { $failCount = $counts['FAIL'].Count }
exit $(if ($failCount -gt 0) { 1 } else { 0 })
