# ARK Project backend (jailbird): one-time setup on Windows (no admin needed except the optional firewall step).
# Run from anywhere:  powershell -ExecutionPolicy Bypass -File <repo>\backend\scripts\setup-windows.ps1 [-Autostart]
#   -Autostart  also start the backend at every logon (a Scheduled Task for this user, hidden window)
param([switch]$Autostart)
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
& $vpy -m pip install -e ".[test,usb]" --quiet
Write-Host 'Installed.'

# 3. Tests (must pass before anything is served)
& $vpy -m pytest -q
if ($LASTEXITCODE -ne 0) { throw 'Tests failed - not continuing.' }

# 4. Data folder, master key, home CA, first admin token (saved to Windows Credential Manager)
& (Join-Path $backend '.venv\Scripts\jailbird.exe') init

# 4b. Publish the ARK theme and the ARK agent into the repo (idempotent: unchanged versions are kept as they are).
#     The ARK app packages come from the CI artifact "ark-repo":  jailbird repo add <file.deb> --publish
$repoRoot = Split-Path -Parent $backend
$jb = Join-Path $backend '.venv\Scripts\jailbird.exe'
foreach ($src in @('themes\ark', 'hub\agent')) {
  $path = Join-Path $repoRoot $src
  if (Test-Path $path) { & $jb repo build $path --publish | Out-Null; Write-Host "Repo: published $src" }
}
& $jb schedules defaults   # alerts, signing watch, blobs, better routes, tool releases (run inside `jailbird serve`)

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
# 7. Optional: start at every logon
if ($Autostart) {
  $action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -WindowStyle Hidden -Command `"& '$jb' serve`""
  $trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
  $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit ([TimeSpan]::Zero)
  Register-ScheduledTask -TaskName 'ARK Project backend' -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
  Write-Host 'Autostart: the backend starts at every logon (Task Scheduler: "ARK Project backend").'
}
Write-Host ''
Write-Host "Start the server now:  $jb serve"
Write-Host "Pair a device:          $jb device pair --name <name>   (then on the device: ark enroll <this PC> <code>)"
