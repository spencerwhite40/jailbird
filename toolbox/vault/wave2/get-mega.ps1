# ARK: fetch the Legacy Archives folders that are still missing, with MEGA's own command-line tool (MEGAcmd).
#   Needs MEGAcmd installed first: https://mega.io/cmd  (Windows, 64-bit installer)
#   Reads la_status.json for what is missing; saves to jailbird-toolbox\mega\<Category>\<Folder>\
#   Safe to rerun: folders that already hold all their files are skipped. Smallest folders first.
$ErrorActionPreference = 'Continue'
$tb   = "$env:USERPROFILE\Downloads\jailbird-toolbox"
$dest = "$tb\mega"
$log  = "$tb\mega-log.txt"
$link = 'https://mega.nz/folder/k4FAXCIB#Fk7pxs6ikYzL3YBvAGX5ig'
$mc   = "$env:LOCALAPPDATA\MEGAcmd"
$cli  = "$mc\MEGAclient.exe"
function Say([string]$s) { $line = "{0}  {1}" -f (Get-Date -Format 'HH:mm:ss'), $s; $line; Add-Content -LiteralPath $log -Value $line -Encoding UTF8 }

if (-not (Test-Path $cli)) {
  Say "MEGAcmd is not installed (looked for $cli)."
  Say "Install it from https://mega.io/cmd (Windows 64-bit), then run this again."
  return
}
$env:PATH += ";$mc"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
New-Item -ItemType Directory -Force $dest | Out-Null
function Mega { & $cli @args 2>&1 | ForEach-Object { "$_" } }

Say "== MEGA: opening the archive folder..."
Mega logout | Out-Null
$r = Mega login $link
$r | ForEach-Object { Say "   login: $_" }
$top = @(Mega ls /)
Say ("   top level: " + ($top -join ' | '))
# The eight categories should be at the top. If they sit one level down, use that level as the base.
$base = ''
if ($top -notcontains 'Utilities') {
  foreach ($t in $top) { if (@(Mega ls "/$t") -contains 'Utilities') { $base = "/$t"; break } }
}
Say "   base path: '$base'"

$all  = (Get-Content -LiteralPath "$tb\la_status.json" -Raw -Encoding UTF8 | ConvertFrom-Json)
$todo = @($all | ForEach-Object { $_ } | Where-Object { -not $_.have } | Sort-Object bytes)
Say ("== MEGA: {0} folders to fetch, {1:N1} GB, smallest first" -f $todo.Count, (($todo | Measure-Object bytes -Sum).Sum / 1GB))

$done = 0; $failed = 0
foreach ($f in $todo) {
  $parts = $f.folder -split '/', 2
  $cat = $parts[0]; $name = $parts[1]
  $local = Join-Path (Join-Path $dest $cat) $name
  $have = 0
  $pre = Get-ChildItem -LiteralPath (Join-Path $dest $cat) -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name.Normalize() -eq $name.Normalize() } | Select-Object -First 1
  if ($pre) { $local = $pre.FullName }
  if (Test-Path -LiteralPath $local) { $have = @(Get-ChildItem -LiteralPath $local -Recurse -File -ErrorAction SilentlyContinue).Count }
  if ($have -ge $f.files) { Say "   have  $($f.folder) ($have files)"; $done++; continue }
  New-Item -ItemType Directory -Force (Join-Path $dest $cat) | Out-Null
  Say ("   get   {0}  ({1:N0} MB, {2} files)" -f $f.folder, ($f.bytes / 1MB), $f.files)
  # Accented names can be stored two ways (one character, or letter + accent mark). Try each until one is found.
  $tried = @()
  foreach ($form in 'FormC', 'FormD', '') {
    $remote = if ($form) { $f.folder.Normalize([Text.NormalizationForm]$form) } else { $f.folder }
    if ($tried -contains $remote) { continue }
    $tried += $remote
    $out = Mega get --ignore-quota-warn "$base/$remote" (Join-Path $dest $cat)
    $out | Select-Object -Last 3 | ForEach-Object { Say "         $_" }
    if (@(Get-ChildItem -LiteralPath (Join-Path $dest $cat) -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name.Normalize() -eq $name.Normalize() }).Count) { break }
  }
  $hit = Get-ChildItem -LiteralPath (Join-Path $dest $cat) -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name.Normalize() -eq $name.Normalize() } | Select-Object -First 1
  if ($hit) { $local = $hit.FullName }
  $now = 0
  if (Test-Path -LiteralPath $local) { $now = @(Get-ChildItem -LiteralPath $local -Recurse -File -ErrorAction SilentlyContinue).Count }
  if ($now -ge $f.files) { Say "   ok    $($f.folder) ($now files)"; $done++ }
  else { Say "   SHORT $($f.folder): $now of $($f.files) files"; $failed++ }
}
Say "== MEGA DONE this pass: $done complete, $failed incomplete. Run again later to retry the incomplete ones (MEGA limits free downloads per day)."
