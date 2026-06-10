$ErrorActionPreference = "Stop"

function Test-IsAdministrator {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = [Security.Principal.WindowsPrincipal]::new($identity)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

if (-not (Test-IsAdministrator)) {
    Start-Process -FilePath "powershell.exe" -Verb RunAs -ArgumentList @(
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        $PSCommandPath
    )
    exit 0
}

$agentRoot = Join-Path $env:TEMP "xs_studio_mcp_agent"
if (-not (Test-Path -LiteralPath $agentRoot)) {
    Write-Host "No XS Studio MCP agent directory found: $agentRoot"
    exit 0
}

Get-ChildItem -LiteralPath $agentRoot -Directory | ForEach-Object {
    $readyPath = Join-Path $_.FullName "ready.json"
    $stopPath = Join-Path $_.FullName "stop"
    if (-not (Test-Path -LiteralPath $readyPath)) {
        return
    }

    $ready = Get-Content -LiteralPath $readyPath -Raw | ConvertFrom-Json
    $pidValue = [int]$ready.pid
    Set-Content -LiteralPath $stopPath -Value "stop" -Encoding UTF8
    Start-Sleep -Seconds 5

    $process = Get-Process -Id $pidValue -ErrorAction SilentlyContinue
    if ($process) {
        Stop-Process -Id $pidValue -Force
        Write-Host "Stopped XS Studio MCP agent PID $pidValue from $($_.FullName)"
    } else {
        Write-Host "XS Studio MCP agent already stopped for $($_.FullName)"
    }
}
