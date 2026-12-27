#requires -Version 5.1
<#
  yara-scan.ps1 - run YARA rules on Windows by delegating to the WSL interpreter.
  WHY: yara-python has no wheel for Python 3.15 on this host (build needs MSVC);
  WSL python3.12 already ships yara-python 4.5.4. One code path, no extra installs.
  Usage: .\yara-scan.ps1 -Rules <file.yar> -Target <file|dir>
  Exit: 0 = no match, 1 = match found or error.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Rules,
    [Parameter(Mandatory = $true)][string]$Target,
    [string]$Distro = 'Ubuntu-24.04'
)

$ErrorActionPreference = 'Stop'

function To-WslPath([string]$p) {
    $full = (Resolve-Path -LiteralPath $p).Path
    $drive = $full.Substring(0, 1).ToLower()
    $rest = $full.Substring(2) -replace '\\', '/'
    return "/mnt/$drive$rest"
}

$rulesWsl = To-WslPath $Rules
$targetWsl = To-WslPath $Target

$py = @"
import sys, yara, json
rules = yara.compile(filepath='$rulesWsl')
target = '$targetWsl'
hits = []
try:
    for m in rules.match(target):
        hits.append({'rule': m.rule, 'tags': list(m.tags), 'namespace': m.namespace})
except yara.Error:
    for root, _dirs, files in __import__('os').walk(target):
        for f in files:
            try:
                for m in rules.match(__import__('os').path.join(root, f)):
                    hits.append({'rule': m.rule, 'file': __import__('os').path.join(root, f)})
            except yara.Error:
                pass
print(json.dumps(hits))
sys.exit(1 if hits else 0)
"@

# Write the probe with LF endings so WSL python parses it cleanly.
$tmp = [System.IO.Path]::GetTempFileName()
try {
    [System.IO.File]::WriteAllText($tmp, $py.Replace("`r`n", "`n"), (New-Object System.Text.UTF8Encoding($false)))
    $tmpWsl = To-WslPath $tmp
    $out = & wsl.exe -d $Distro -u efka -- python3 $tmpWsl 2>&1
    $code = $LASTEXITCODE
    if ($code -ne 0 -and -not $out) { Write-Output 'yara-scan: ERROR (no output from WSL)' }
    else { Write-Output $out }
    exit $code
} finally {
    if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue }
}
