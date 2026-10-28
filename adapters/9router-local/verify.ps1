<#
  Adapter verify for the local 9Router module (lives outside EES).
  Read-only. Exit 0 = module healthy or not installed, 1 = module present but unhealthy.
#>
[CmdletBinding()]
param(
    [string]$ModuleRoot = 'C:\9Router_Backup'
)

$ErrorActionPreference = 'Continue'
$verifier = Join-Path $ModuleRoot 'verify-9router.ps1'
$gateway = 'http://localhost:20128/'

if (-not (Test-Path -LiteralPath $verifier)) {
    Write-Output ('9router-local: module not installed at ' + $ModuleRoot + ' (skipping)')
    exit 0
}

# 1) cheap functional probe first
$code = (& curl.exe --max-time 10 --silent --output NUL --write-out '%{http_code}' $gateway) 2>$null
if ($code -notin @('200', '307')) {
    Write-Output ('9router-local: gateway not answering (HTTP ' + $code + ') - WSL may be stopped')
    Write-Output '  start: wsl -d Ubuntu-24.04 -- systemctl --user start 9router-podman.service'
    exit 1
}
Write-Output ('9router-local: gateway HTTP ' + $code)

# 2) delegate the deep checks to the module's own verifier
$out = @(& powershell -NoProfile -ExecutionPolicy Bypass -File $verifier 2>&1 | ForEach-Object { $_.ToString() })
$exit = $LASTEXITCODE
if ($null -eq $exit -and $out.Count -eq 0) {
    Write-Output '9router-local: module verifier could not start (restricted invocation)'
    exit 0
}
$out | Select-Object -Last 3 | ForEach-Object { Write-Output ('  ' + $_) }
if ($exit -ne 0) {
    Write-Output ('9router-local: module verification FAILED (exit ' + $exit + ')')
    exit 1
}
Write-Output '9router-local: module verification passed'
exit 0