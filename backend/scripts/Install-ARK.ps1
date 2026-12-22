# ARK Project: one-file installer for the home server on Windows. Download this file and run it:
#   powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\Downloads\Install-ARK.ps1"
# It gets the code (Git, only the folders the server needs), runs the tested setup script (Python, tests, data
# folder, home CA, owner token, ARK repo, recurring jobs, start at logon), starts the server, puts two shortcuts on
# the desktop and opens the Command Center. Run it again any time to update.
#   -Dir <folder>    where ARK lives (default: your user folder\ARK)
#   -NoAutostart     do not start the server at every logon
#   -NoServe         do not start the server now
#   -NoLaunch        do not open the Command Center
param([string]$Dir = (Join-Path $env:USERPROFILE 'ARK'), [switch]$NoAutostart, [switch]$NoServe, [switch]$NoLaunch)
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$repo = 'https://github.com/spencerwhite40/jailbird.git'
$folders = @('backend', 'docs', 'hub', 'themes', 'brand', 'toolbox/matrix', 'toolbox/devplatform', 'toolbox/recipes',
             'toolbox/hosts', 'toolbox/vault')

function Step($text) { Write-Host ''; Write-Host "== $text" -ForegroundColor Green }

Step 'Git'
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
  Write-Host 'Installing Git (winget)...'
  winget install -e --id Git.Git --scope user --accept-package-agreements --accept-source-agreements
  $env:Path = [Environment]::GetEnvironmentVariable('Path', 'User') + ';' + [Environment]::GetEnvironmentVariable('Path', 'Machine')
  if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw 'Git was installed but is not on the path yet. Open a new PowerShell window and run this file again.' }
}
git --version

Step "Code -> $Dir"
if (Test-Path (Join-Path $Dir '.git')) {
  git -C $Dir pull --ff-only
  if ($LASTEXITCODE -ne 0) { throw 'Could not update the code (git pull failed).' }
} else {
  if ((Test-Path $Dir) -and (Get-ChildItem -Force $Dir | Select-Object -First 1)) { throw "$Dir exists and is not empty. Pass -Dir with another folder." }
  git clone --depth 1 --filter=blob:none --sparse $repo $Dir
  if ($LASTEXITCODE -ne 0) { throw 'Could not download the code (git clone failed).' }
  git -C $Dir sparse-checkout set @folders
  if ($LASTEXITCODE -ne 0) { throw 'Could not select the server folders (git sparse-checkout failed).' }
}

Step 'Setup (Python, tests, data folder, certificates, ARK repo, recurring jobs)'
$setup = Join-Path $Dir 'backend\scripts\setup-windows.ps1'
if ($NoAutostart) { powershell -ExecutionPolicy Bypass -File $setup } else { powershell -ExecutionPolicy Bypass -File $setup -Autostart }
if ($LASTEXITCODE -ne 0) { throw 'Setup did not finish. The lines above say why. Nothing is being served.' }
$jb = Join-Path $Dir 'backend\.venv\Scripts\jailbird.exe'

Step 'Desktop shortcuts'
$desktop = [Environment]::GetFolderPath('Desktop')
$shell = New-Object -ComObject WScript.Shell
$lnk = $shell.CreateShortcut((Join-Path $desktop 'ARK Command Center.lnk'))
$lnk.TargetPath = $jb
$lnk.Arguments = 'desktop'
$lnk.WorkingDirectory = (Join-Path $Dir 'backend')
$lnk.Description = 'ARK Project Command Center'
$lnk.Save()
Set-Content -Path (Join-Path $desktop 'ARKOS.url') -Value "[InternetShortcut]`r`nURL=http://localhost:8080/os/" -Encoding ASCII
Write-Host 'Added "ARK Command Center" and "ARKOS" to the desktop.'

if (-not $NoServe) {
  Step 'Server'
  $up = $false
  try { $up = (Invoke-RestMethod -Uri 'http://127.0.0.1:8080/v1/health' -TimeoutSec 3).ok } catch {}
  if (-not $up) {
    Start-Process -FilePath $jb -ArgumentList 'serve' -WindowStyle Hidden
    foreach ($i in 1..30) {
      Start-Sleep -Seconds 1
      try { $up = (Invoke-RestMethod -Uri 'http://127.0.0.1:8080/v1/health' -TimeoutSec 3).ok } catch {}
      if ($up) { break }
    }
  }
  if ($up) { Write-Host 'The server is running.' } else { Write-Host "The server did not answer yet. Start it by hand to see why:  `"$jb`" serve" -ForegroundColor Yellow }
}

Step 'Where devices find it'
$ips = @(Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
         Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' } | ForEach-Object { $_.IPAddress })
foreach ($ip in $ips) {
  Write-Host "  ARKOS in any browser on your Wi-Fi:   http://${ip}:8080/os/"
  Write-Host "  ARK repo for Cydia, Sileo or Zebra:   http://${ip}:8080/repo/"
}
Write-Host '  If a phone cannot open those, run the firewall line printed above once in an ADMIN PowerShell,'
Write-Host '  and check that this Wi-Fi is set to Private in Windows network settings.'
Write-Host ''
Write-Host 'Next:'
Write-Host "  Day 1 of the day log:   `"$jb`" os day-one $(Get-Date -Format 'yyyy-MM-dd')"
Write-Host "  Yourself as admin:      `"$jb`" os person <your name> --level admin --family"
Write-Host "  Pair a device:          `"$jb`" device pair --name <name>"
Write-Host "  The full checklist:     $(Join-Path $Dir 'docs\GO_LIVE.md')"

if (-not $NoLaunch) {
  Step 'Command Center'
  Start-Process -FilePath $jb -ArgumentList 'desktop' -WorkingDirectory (Join-Path $Dir 'backend')
}
