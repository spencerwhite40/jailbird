# Jailbird backend: one-time setup on Windows (no admin needed except the optional firewall step).
# Run from anywhere:  powershell -ExecutionPolicy Bypass -File <repo>\backend\scripts\setup-windows.ps1
$ErrorActionPreference = 'Stop'
$backend = Split-Path -Parent $PSScriptRoot
Set-Location $backend

# 1. Python 3.12+
function Find-Python {
  foreach ($c in @('py -3.13','py -3.12','python')) {
    try { $v = & ([scriptblock]::Create("$c -c `"import sys;print(sys.version_info[:2]>=(3,12))`"")) 2>$null; if ($v -eq 'True') { return $c } } catch {}
  }
  return $null
}
$py = Find-Python
if (-not $py) {
  Write-Host 'Installing Python 3.12 (winget)...'
  winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
  $env:Path = [Environment]::GetEnvironmentVariable('Path','User') + ';' + [Environment]::GetEnvironmentVariable('Path','Machine')
  $py = Find-Python
  if (-not $py) { throw 'Python 3.12 still not found. Open a new PowerShell window and run this script again.' }
}
Write-Host "Python: $py"

# 2. Virtual environment + install
if (-not (Test-Path .venv)) { Invoke-Expression "$py -m venv .venv" }
$vpy = Join-Path $backend '.venv\Scripts\python.exe'
& $vpy -m pip install --upgrade pip --quiet
& $vpy -m pip install -e ".[test]" --quiet
Write-Host 'Installed.'

# 3. Tests (must pass before anything is served)
& $vpy -m pytest -q
if ($LASTEXITCODE -ne 0) { throw 'Tests failed - not continuing.' }

# 4. Data folder, master key, home CA, first admin token (saved to Windows Credential Manager)
& (Join-Path $backend '.venv\Scripts\jailbird.exe') init

# 5. Register the MCP server with Claude Code for this project, if Claude Code is installed
$mcp = Join-Path $backend '.venv\Scripts\jailbird-mcp.exe'
if (Get-Command claude -ErrorAction SilentlyContinue) {
  Push-Location (Split-Path -Parent $backend)
  claude mcp remove jailbird --scope local 2>$null | Out-Null
  claude mcp add jailbird --scope local -- "$mcp"
  Pop-Location
  Write-Host 'Claude Code: jailbird MCP server registered for this repo.'
} else {
  Write-Host "Claude Code not found. After installing it, run in the repo folder:  claude mcp add jailbird --scope local -- `"$mcp`""
}

# 6. Firewall (needs admin): allow the two listeners on PRIVATE networks only
$rule = 'Jailbird backend (private networks)'
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if ($isAdmin) {
  if (-not (Get-NetFirewallRule -DisplayName $rule -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -DisplayName $rule -Direction Inbound -Protocol TCP -LocalPort 8443,8080 -Profile Private -Action Allow | Out-Null
  }
  Write-Host 'Firewall: ports 8443/8080 open on private networks only.'
} else {
  Write-Host "Firewall: to let devices on your Wi-Fi reach the server, run once in an ADMIN PowerShell:"
  Write-Host "  New-NetFirewallRule -DisplayName '$rule' -Direction Inbound -Protocol TCP -LocalPort 8443,8080 -Profile Private -Action Allow"
  Write-Host '  (and make sure your home Wi-Fi is set to Private in Windows network settings)'
}
Write-Host ''
Write-Host "Start the server:  $backend\.venv\Scripts\jailbird.exe serve"
