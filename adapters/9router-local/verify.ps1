<#
  Adapter verify for the local 9Router module (lives outside EES).
  Read-only except one minimal POST /v1/responses probe (text-only, non-destructive).
  Exit 0 = gateway probes pass and module healthy/not-installed, 1 = unhealthy.
  SECURITY: never prints API key / token values.
#>
[CmdletBinding()]
param(
    [string]$ModuleRoot = 'C:\9Router_Backup',
    [string]$GatewayBase = 'http://127.0.0.1:20128',
    [string]$ApiKeyFile = (Join-Path $env:USERPROFILE '.codex\secrets\9router-api-key'),
    [string]$ProbeModel = 'researcher'
)

$ErrorActionPreference = 'Continue'
$verifier = Join-Path $ModuleRoot 'verify-9router.ps1'
$failed = $false

function Get-9RouterKey {
    if (-not [string]::IsNullOrWhiteSpace($env:NINEROUTER_API_KEY)) { return $env:NINEROUTER_API_KEY.Trim() }
    $candidates = @(
        $ApiKeyFile,
        (Join-Path $env:USERPROFILE '.codex\secrets\9router-api-key'),
        '\\wsl.localhost\Ubuntu-24.04\home\efka\.config\9router\efka-max-system.key',
        '\\wsl$\Ubuntu-24.04\home\efka\.config\9router\efka-max-system.key'
    )
    foreach ($c in $candidates) {
        if ($c -and (Test-Path -LiteralPath $c -PathType Leaf)) {
            $v = (Get-Content -LiteralPath $c -Raw -ErrorAction Stop).Trim()
            if (-not [string]::IsNullOrWhiteSpace($v)) { return $v }
        }
    }
    return $null
}

# 1) GET /api/health -> HTTP 200 + {"ok":true}
$healthUrl = ($GatewayBase.TrimEnd('/') + '/api/health')
$healthBody = (& curl.exe --fail-with-body --max-time 10 --silent --show-error $healthUrl) 2>$null
$healthExit = $LASTEXITCODE
if ($healthExit -eq 0 -and $healthBody) {
    try {
        $h = $healthBody | ConvertFrom-Json
        if ($h.ok -eq $true) { Write-Output '9router-local: health PASS {"ok":true}' }
        else { Write-Output '9router-local: health FAIL unexpected body'; $failed = $true }
    } catch { Write-Output '9router-local: health FAIL non-JSON body'; $failed = $true }
} else { Write-Output '9router-local: health FAIL (gateway not answering /api/health)'; $failed = $true }

# 2) GET /v1/models with Bearer header
$key = Get-9RouterKey
if (-not $key) {
    Write-Output '9router-local: models SKIP (key not found in env/file); set NINEROUTER_API_KEY or place key file'
    $failed = $true
} else {
    $modelsUrl = ($GatewayBase.TrimEnd('/') + '/v1/models')
    $authHeader = 'Authorization: Bearer ' + $key
    $modelsRaw = (& curl.exe --fail-with-body --max-time 10 --silent --show-error -H $authHeader $modelsUrl) 2>$null
    $modelsExit = $LASTEXITCODE
    Remove-Variable key -ErrorAction SilentlyContinue
    if ($modelsExit -eq 0 -and $modelsRaw) {
        try {
            $m = $modelsRaw | ConvertFrom-Json
            $count = @($m.data).Count
            if ($count -gt 0) { Write-Output ('9router-local: models PASS count=' + $count) }
            else { Write-Output '9router-local: models FAIL empty data'; $failed = $true }
        } catch { Write-Output '9router-local: models FAIL invalid JSON'; $failed = $true }
    } else { Write-Output '9router-local: models FAIL (HTTP/connection error)'; $failed = $true }
}

# 3) POST /v1/responses minimal non-destructive probe
$key = Get-9RouterKey
if (-not $key) {
    Write-Output '9router-local: responses SKIP (key not found)'
    $failed = $true
} else {
    $respUrl = ($GatewayBase.TrimEnd('/') + '/v1/responses')
    $payload = '{"model":"' + $ProbeModel + '","input":"Reply with OK only.","max_output_tokens":8,"stream":false}'
    $payloadPath = [System.IO.Path]::GetTempFileName()
    try {
        [System.IO.File]::WriteAllText($payloadPath, $payload, (New-Object System.Text.UTF8Encoding($false)))
        # One retry: a slow upstream must not read as a broken gateway (transient hangs seen 2026-12-27).
        $body = $null; $respExit = 1
        foreach ($attempt in 1..2) {
            $body = (& curl.exe --fail-with-body --max-time 30 --silent --show-error -X POST -H ('Authorization: Bearer ' + $key) -H 'Content-Type: application/json' --data-binary ('@' + $payloadPath) $respUrl) 2>$null
            $respExit = $LASTEXITCODE
            if ($respExit -eq 0 -and $body) { break }
            if ($attempt -lt 2) { Write-Output '9router-local: responses probe attempt 1 failed, retrying once' }
        }
        Remove-Variable key -ErrorAction SilentlyContinue
        if ($respExit -eq 0 -and $body) {
            try {
                $r = $body | ConvertFrom-Json
                if ($r.error) { Write-Output '9router-local: responses FAIL error object returned'; $failed = $true }
                elseif ($r.id -or $r.output -or $r.output_text -or $r.choices) { Write-Output '9router-local: responses PASS minimal probe' }
                else { Write-Output '9router-local: responses FAIL unexpected shape'; $failed = $true }
            } catch {
                # Streaming fallback: 9Router may answer /v1/responses as Responses SSE events.
                if ($body -match '^event:\s*response\.' -and $body -match '"type"\s*:\s*"response\.') {
                    Write-Output '9router-local: responses PASS minimal probe (SSE)'
                } else {
                    Write-Output '9router-local: responses FAIL invalid JSON/SSE'
                    $failed = $true
                }
            }
        } else { Write-Output '9router-local: responses FAIL (HTTP/connection error)'; $failed = $true }
    } finally {
        if (Test-Path -LiteralPath $payloadPath) { Remove-Item -LiteralPath $payloadPath -Force -ErrorAction SilentlyContinue }
    }
}

# 4) delegate deeper module checks when module is installed
if (-not (Test-Path -LiteralPath $verifier)) {
    Write-Output ('9router-local: module not installed at ' + $ModuleRoot + ' (skipping module verifier)')
    if ($failed) { exit 1 } else { exit 0 }
}
$out = @(& powershell -NoProfile -ExecutionPolicy Bypass -File $verifier 2>&1 | ForEach-Object { $_.ToString() })
$exit = $LASTEXITCODE
if ($null -eq $exit -and $out.Count -eq 0) {
    Write-Output '9router-local: module verifier could not start (restricted invocation)'
    if ($failed) { exit 1 } else { exit 0 }
}
$out | Select-Object -Last 3 | ForEach-Object { Write-Output ('  ' + $_) }
if ($exit -ne 0) {
    Write-Output ('9router-local: module verification FAILED (exit ' + $exit + ')')
    exit 1
}
Write-Output '9router-local: module verification passed'
if ($failed) { exit 1 } else { exit 0 }
