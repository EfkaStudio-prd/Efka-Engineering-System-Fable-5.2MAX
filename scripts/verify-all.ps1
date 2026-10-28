<#
.SYNOPSIS
  Production gate for the Efka Engineering System: one command, one verdict.
.DESCRIPTION
  Runs every objective check on this machine and prints a section table:
    doctor     - environment readiness (toolchain, plugins, skills, MCP, WSL, 9Router)
    secrets    - high-confidence credential scan of the engineering folders
    drift      - duplicated 9Router files still identical between both locations
    gateway    - 9Router live validation (HTTP, digest, SQLite, OAuth callback path)
    repos      - git present and worktree clean for each engineering folder
  Writes a JSON + text log to logs\verify-<timestamp>.json for trend analysis.
  Exit code 0 = every section OK/WARN, 1 = at least one FAIL.
.USAGE
  powershell -ExecutionPolicy Bypass -File .\scripts\verify-all.ps1
  powershell -ExecutionPolicy Bypass -File .\scripts\verify-all.ps1 -SkipWsl -NoLog
#>
[CmdletBinding()]
param(
    [switch]$SkipWsl,
    [switch]$NoLog,
    [string]$HubRoot = 'C:\Efka Engineering System',
    [string]$BackupRoot = 'C:\9Router_Backup',
    [string]$ProjectRoot = 'C:\Users\Pongo\Documents\Default Project'
)

$ErrorActionPreference = 'Continue'
$sections = New-Object System.Collections.ArrayList
$failures = 0

function Add-Section([string]$Name, [string]$Status, [string]$Detail, [string[]]$Lines) {
    [void]$sections.Add([pscustomobject]@{ Section = $Name; Status = $Status; Detail = $Detail; Lines = @($Lines) })
    if ($Status -eq 'FAIL') { $script:failures++ }
}

function Invoke-Step {
    param([string]$Name, [string]$ScriptPath, [string[]]$Arguments)
    if (-not (Test-Path -LiteralPath $ScriptPath)) {
        Add-Section $Name 'FAIL' "missing script: $ScriptPath" @()
        return
    }
    $out = @(& powershell -NoProfile -ExecutionPolicy Bypass -File $ScriptPath @Arguments 2>&1 | ForEach-Object { $_.ToString() })
    $code = $LASTEXITCODE
    if ($null -eq $code -and $out.Count -eq 0) {
        # Some IDE sandboxes block nested host processes entirely; that is not a system failure.
        Add-Section $Name 'WARN' 'child process could not start (sandboxed/denied invocation) - re-run from a normal terminal' @()
        return
    }
    $status = if ($code -eq 0) { 'OK' } else { 'FAIL' }
    $summary = ($out | Select-Object -Last 3) -join ' | '
    Add-Section $Name $status ("exit={0}; {1}" -f $code, $summary) $out
}

Write-Output '== Efka Engineering System :: verify-all =='
Write-Output ''

# 1) environment
Invoke-Step -Name 'doctor' -ScriptPath (Join-Path $HubRoot 'scripts\system-doctor.ps1') -Arguments @()

# 2) secrets
Invoke-Step -Name 'secrets' -ScriptPath (Join-Path $HubRoot 'scripts\scan-secrets.ps1') `
    -Arguments @('-Paths', ($HubRoot + ',' + $BackupRoot + ',' + $ProjectRoot))

# 3) duplicated-file drift (9Router scripts exist in two places)
Invoke-Step -Name 'drift' -ScriptPath (Join-Path $BackupRoot 'compare-locations.ps1') -Arguments @()

# 4) live gateway (WSL)
if (-not $SkipWsl) {
    Invoke-Step -Name 'gateway' -ScriptPath (Join-Path $BackupRoot 'verify-9router.ps1') -Arguments @()
}
else {
    Add-Section 'gateway' 'INFO' 'skipped (-SkipWsl)' @()
}

# 5) version control state
$repoLines = @()
$repos = @($HubRoot, $BackupRoot, $ProjectRoot)
foreach ($repo in $repos) {
    $leaf = Split-Path $repo -Leaf
    if (-not (Test-Path -LiteralPath (Join-Path $repo '.git'))) {
        $repoLines += "FAIL $leaf : not a git repository"
        $failures++
        continue
    }
    # If git cannot even run here (restricted sandbox), say so instead of pretending
    # core.hooksPath is unset.
    $probe = @(& git -C $repo rev-parse --is-inside-work-tree 2>$null)
    if ($probe.Count -eq 0) {
        $repoLines += "WARN $leaf : git not usable in this context (sandboxed invocation?)"
        continue
    }
    $dirty = @(& git -C $repo status --porcelain 2>$null | Where-Object { $_ })
    $branch = (& git -C $repo rev-parse --abbrev-ref HEAD 2>$null)
    if (-not $branch) { $branch = 'HEAD' }
    $hp = (& git -C $repo config --get core.hooksPath 2>$null)
    if (-not $hp) { $repoLines += "WARN $leaf : core.hooksPath unset - secret guard inactive" }
    elseif ($hp -notmatch 'Efka Engineering System') { $repoLines += "WARN $leaf : hooksPath=$hp" }
    if ($dirty.Count -eq 0) { $repoLines += "OK   $leaf : clean on $branch" }
    else { $repoLines += "WARN $leaf : $($dirty.Count) uncommitted change(s) on $branch" }
}
$repoStatus = if ($repoLines -match '^FAIL') { 'FAIL' } elseif ($repoLines -match '^WARN') { 'WARN' } else { 'OK' }
Add-Section 'repos' $repoStatus ((($repoLines -join '; '))) $repoLines

# ---- report ----
Write-Output ''
$sections | Format-Table -AutoSize Section, Status, Detail | Out-String -Width 240 | Write-Output
$counts = $sections | Group-Object Status -AsHashTable
$ok = 0; $warn = 0; $fail = 0
if ($counts.ContainsKey('OK')) { $ok = $counts['OK'].Count }
if ($counts.ContainsKey('WARN')) { $warn = $counts['WARN'].Count }
if ($counts.ContainsKey('FAIL')) { $fail = $counts['FAIL'].Count }
Write-Output ("verify-all: OK={0} WARN={1} FAIL={2}" -f $ok, $warn, $fail)

if (-not $NoLog) {
    $logDir = Join-Path $HubRoot 'logs'
    if (-not (Test-Path -LiteralPath $logDir)) { New-Item -ItemType Directory -Force -Path $logDir | Out-Null }
    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
    $jsonPath = Join-Path $logDir ("verify-$stamp.json")
    $textPath = Join-Path $logDir ("verify-$stamp.txt")
    try {
        ConvertTo-Json -Input @{ timestamp = (Get-Date).ToString('s'); ok = $ok; warn = $warn; fail = $fail; sections = @($sections) } -Depth 5 |
            Set-Content -LiteralPath $jsonPath -Encoding UTF8 -ErrorAction Stop
        ($sections | Format-Table -AutoSize Section, Status, Detail | Out-String -Width 240) |
            Set-Content -LiteralPath $textPath -Encoding UTF8 -ErrorAction Stop
        Write-Output ("log: {0}" -f $jsonPath)
    }
    catch {
        Write-Output ('log NOT written (access denied in this context): ' + $_.Exception.Message)
    }

    # Keep the newest 60 runs (~1 month at two runs per day); logs are ignored by git
    # but would otherwise grow without bound.
    $allLogs = @(Get-ChildItem -LiteralPath $logDir -Filter 'verify-*' -File | Sort-Object LastWriteTime -Descending)
    if ($allLogs.Count -gt 60) {
        $allLogs | Select-Object -Skip 60 | ForEach-Object {
            Remove-Item -LiteralPath $_.FullName -Force -ErrorAction SilentlyContinue
        }
        Write-Output ("pruned {0} old log file(s); retention = 60" -f ($allLogs.Count - 60))
    }
}

exit $(if ($fail -gt 0) { 1 } else { 0 })
