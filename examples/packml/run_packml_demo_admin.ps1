$ErrorActionPreference = "Stop"

$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..\..")).Path
$python = Join-Path $root ".venv\Scripts\python.exe"
$demo = Join-Path $root "examples\packml\create_packml_demo.py"
$log = Join-Path $root "examples\packml\packml_demo_admin.log"
$projectPath = "examples\packml\PackML_$((Get-Date).ToString('yyyyMMdd_HHmmss')).project"

if (-not (Test-Path -LiteralPath $python)) {
    throw "Python virtual environment not found: $python"
}
if (-not (Test-Path -LiteralPath $demo)) {
    throw "PackML demo script not found: $demo"
}

$quotedRoot = $root.Replace("'", "''")
$quotedPython = $python.Replace("'", "''")
$quotedDemo = $demo.Replace("'", "''")
$quotedLog = $log.Replace("'", "''")
$quotedProjectPath = $projectPath.Replace("'", "''")
$command = @"
Set-Location -LiteralPath '$quotedRoot'
Remove-Item -LiteralPath '$quotedLog' -Force -ErrorAction SilentlyContinue
`$env:XS_STUDIO_RUN_WITH_UI = '1'
`$env:XS_STUDIO_REUSE_WINDOW = '1'
`$env:PYTHONIOENCODING = 'utf-8:replace'
& '$quotedPython' '$quotedDemo' --fresh --reuse-window --project-path '$quotedProjectPath' 2>&1 | Tee-Object -FilePath '$quotedLog'
Write-Host ''
Write-Host 'Project: $quotedProjectPath'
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
