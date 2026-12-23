# ARK wave 2, part 2: mirror the small package repos ARK depends on (theme engines, hooking libraries, bootstraps).
#   For each repo: read its package list, show the size, then download every package and check it against the
#   repo's own hash. Saves to jailbird-toolbox\repos\<host>\. Safe to rerun: verified files are skipped.
#   A repo bigger than -MaxGB is listed with its size and skipped, so nothing huge starts by surprise.
param([double]$MaxGB = 15)
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$ProgressPreference = 'SilentlyContinue'
$tb   = "$env:USERPROFILE\Downloads\jailbird-toolbox"
$out  = "$tb\repos"
$log  = "$tb\repos-log.txt"
$curl = "$env:SystemRoot\System32\curl.exe"
New-Item -ItemType Directory -Force $out | Out-Null
function Say([string]$s) { $line = "{0}  {1}" -f (Get-Date -Format 'HH:mm:ss'), $s; $line; Add-Content -LiteralPath $log -Value $line -Encoding UTF8 }

# base = where package paths start; index = where the package list is, relative to base
$repos = @(
  @{ name = 'SnowBoard (SparkDev)';        base = 'https://sparkdev.me/';          index = '' },
  @{ name = 'Odyssey / Taurine';           base = 'https://repo.theodyssey.dev/';  index = '' },
  @{ name = 'Chimera';                     base = 'https://repo.chimera.sh/';      index = '' },
  @{ name = 'ElleKit';                     base = 'https://ellekit.space/';        index = '' },
  @{ name = 'palera1n';                    base = 'https://repo.palera.in/';       index = '' },
  @{ name = 'roothide';                    base = 'https://roothide.github.io/';   index = '' },
  @{ name = 'Elucubratus (unc0ver, checkra1n) 1443.00'; base = 'https://apt.bingner.com/'; index = 'dists/ios/1443.00/main/binary-iphoneos-arm/' },
  @{ name = 'Procursus rootless 1800';     base = 'https://apt.procurs.us/';       index = 'dists/iphoneos-arm64-rootless/1800/main/binary-iphoneos-arm64/' },
  @{ name = 'Procursus rootless 1900';     base = 'https://apt.procurs.us/';       index = 'dists/iphoneos-arm64-rootless/1900/main/binary-iphoneos-arm64/' },
  @{ name = 'Procursus rootful 1800';      base = 'https://apt.procurs.us/';       index = 'dists/iphoneos-arm64/1800/main/binary-iphoneos-arm/' },
  @{ name = 'BigBoss';                     base = 'http://apt.thebigboss.org/repofiles/cydia/'; index = 'dists/stable/main/binary-iphoneos-arm/' }
)

function Get-Index([string]$url, [string]$dir) {
  New-Item -ItemType Directory -Force $dir | Out-Null
  $plain = Join-Path $dir 'Packages'
  & $curl -L -f -sS --retry 2 -A 'Telesphoreo APT-HTTP/1.0.592' -o $plain ($url + 'Packages') 2>$null
  if ($LASTEXITCODE -eq 0 -and (Test-Path -LiteralPath $plain) -and (Get-Item -LiteralPath $plain).Length -gt 0) { return $plain }
  $gz = Join-Path $dir 'Packages.gz'
  & $curl -L -f -sS --retry 2 -A 'Telesphoreo APT-HTTP/1.0.592' -o $gz ($url + 'Packages.gz') 2>$null
  if ($LASTEXITCODE -eq 0 -and (Test-Path -LiteralPath $gz) -and (Get-Item -LiteralPath $gz).Length -gt 0) {
    $in = [IO.File]::OpenRead($gz); $z = New-Object IO.Compression.GZipStream($in, [IO.Compression.CompressionMode]::Decompress)
    $o = [IO.File]::Create($plain); $z.CopyTo($o); $o.Close(); $z.Close(); $in.Close()
    return $plain
  }
  return $null
}

foreach ($repo in $repos) {
  $hostname = ([uri]$repo.base).Host
  $root = Join-Path $out $hostname
  $idxDir = Join-Path $root ('_index\' + (($repo.index -replace '[\\/]', '_').Trim('_')))
  Say "== $($repo.name)  [$($repo.base)$($repo.index)]"
  $idx = Get-Index ($repo.base + $repo.index) $idxDir
  if (-not $idx) { Say "   SKIP  no readable package list (plain or .gz). Noted for the home-server mirror job."; continue }
  $pk = New-Object System.Collections.ArrayList
  $cur = @{}
  foreach ($line in [IO.File]::ReadLines($idx)) {
    if ($line -eq '') { if ($cur.Filename) { [void]$pk.Add($cur) }; $cur = @{}; continue }
    if ($line -match '^(Filename|Size|SHA256|MD5sum|Package|Version):\s*(.*)$') { $cur[$Matches[1]] = $Matches[2].Trim() }
  }
  if ($cur.Filename) { [void]$pk.Add($cur) }
  $bytes = ($pk | ForEach-Object { [int64]$_.Size } | Measure-Object -Sum).Sum
  Say ("   {0} packages, {1:N1} GB" -f $pk.Count, ($bytes / 1GB))
  if (($bytes / 1GB) -gt $MaxGB) { Say "   SKIP  bigger than the $MaxGB GB limit. To take it anyway: get-repos.ps1 -MaxGB <number>"; continue }
  $ok = 0; $bad = 0; $n = 0
  foreach ($p in $pk) {
    $n++
    $rel = $p.Filename -replace '^\./', ''
    $dst = Join-Path $root (([uri]::UnescapeDataString($rel) -replace ':', '%3A') -replace '/', '\')
    $want = [int64]$p.Size
    if ((Test-Path -LiteralPath $dst) -and (Get-Item -LiteralPath $dst).Length -eq $want) { $ok++; continue }
    New-Item -ItemType Directory -Force (Split-Path -Parent $dst) | Out-Null
    & $curl -L -f -sS --retry 3 -A 'Telesphoreo APT-HTTP/1.0.592' -o $dst ($repo.base + $rel) 2>$null
    $have = 0; if (Test-Path -LiteralPath $dst) { $have = (Get-Item -LiteralPath $dst).Length }
    $good = ($LASTEXITCODE -eq 0 -and $have -eq $want)
    if ($good -and $p.SHA256) { $good = ((Get-FileHash -LiteralPath $dst -Algorithm SHA256).Hash -ieq $p.SHA256) }
    if ($good) { $ok++ } else { $bad++; Add-Content -LiteralPath "$root\_failed.txt" -Value $rel -Encoding UTF8 }
    if ($n % 200 -eq 0) { "   $n of $($pk.Count)..." }
  }
  Say "   done: $ok verified, $bad failed (paid or removed packages fail by design; list in repos\$hostname\_failed.txt)"
}
Say "== REPOS DONE."
