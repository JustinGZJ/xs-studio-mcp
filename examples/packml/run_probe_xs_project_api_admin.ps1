$ErrorActionPreference = "Stop"

$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..\..")).Path
$python = Join-Path $root ".venv\Scripts\python.exe"
$probe = Join-Path $root "examples\packml\probe_xs_project_api.py"
$log = Join-Path $root "examples\packml\probe_xs_project_api.admin.log"

$quotedRoot = $root.Replace("'", "''")
$quotedPython = $python.Replace("'", "''")
$quotedProbe = $probe.Replace("'", "''")
$quotedLog = $log.Replace("'", "''")
$command = @"
Set-Location -LiteralPath '$quotedRoot'
Remove-Item -LiteralPath '$quotedLog' -Force -ErrorAction SilentlyContinue
`$env:XS_STUDIO_RUN_WITH_UI = '1'
& '$quotedPython' '$quotedProbe' 2>&1 | Tee-Object -FilePath '$quotedLog'
Write-Host ''
Write-Host 'Log: $quotedLog'
Read-Host 'Press Enter to close'
"@

Start-Process -FilePath "powershell.exe" -Verb RunAs -ArgumentList @(
    "-NoProfile",
    "-ExecutionPolicy",
    "Bypass",
    "-NoExit",
    "-Command",
    $command
)
