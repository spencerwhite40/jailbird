# ARK wave 2, part 3: the firmware that is worth holding.
#   firmware-wave2.tsv lists one restore file per device and major iOS version that can be installed WITHOUT saved
#   blobs and ends in a jailbreak that boots by itself (103 files, about 192 GB), straight from Apple's servers.
#   Saves to jailbird-toolbox\firmware\. Safe to stop and rerun: finished files are skipped, partial ones resume.
#   Stops by itself before the drive gets below 15 GB free.
$tb   = "$env:USERPROFILE\Downloads\jailbird-toolbox"
$out  = "$tb\firmware"
$log  = "$tb\firmware-log.txt"
$curl = "$env:SystemRoot\System32\curl.exe"
New-Item -ItemType Directory -Force $out | Out-Null
function Say([string]$s) { $line = "{0}  {1}" -f (Get-Date -Format 'HH:mm:ss'), $s; $line; Add-Content -LiteralPath $log -Value $line -Encoding UTF8 }
$rows = @(Import-Csv -LiteralPath "$tb\firmware-wave2.tsv" -Delimiter "`t")
$total = ($rows | ForEach-Object { [int64]$_.bytes } | Measure-Object -Sum).Sum
Say ("== FIRMWARE: {0} files, {1:N0} GB in the list, smallest first" -f $rows.Count, ($total / 1GB))
$done = 0; $failed = 0; $skipped = 0
foreach ($r in $rows) {
  $name = [uri]::UnescapeDataString(($r.url -split '/')[-1])
  $dst  = Join-Path $out $name
  $want = [int64]$r.bytes
  $tag  = "$name  (iOS $($r.version), $($r.devices))"
  if ((Test-Path -LiteralPath $dst) -and (Get-Item -LiteralPath $dst).Length -eq $want) { $done++; continue }
  if ($r.live -eq 'no') { Say "   skip  $tag : Apple no longer hosts it (the oldest ones are in mega\Firmwares)"; $skipped++; continue }
  $drive = (Get-Item -LiteralPath $out).PSDrive
  if ($drive.Free -lt ($want + 15GB)) { Say ("   STOP  not enough disk space for the rest ({0:N0} GB free). Free some space and run again." -f ($drive.Free / 1GB)); break }
  Say ("   get   {0}  {1:N1} GB" -f $tag, ($want / 1GB))
  & $curl -L -f -sS --retry 5 --retry-delay 5 -C - -o $dst $r.url
  $have = 0; if (Test-Path -LiteralPath $dst) { $have = (Get-Item -LiteralPath $dst).Length }
  if ($have -ne $want) { Say "   SHORT $name : $have of $want bytes (run again to resume)"; $failed++; continue }
  if ($r.sha256) {
    $h = (Get-FileHash -LiteralPath $dst -Algorithm SHA256).Hash.ToLower()
    if ($h -ne $r.sha256.ToLower()) { Say "   BAD   $name : hash does not match Apple's. Renamed to .bad"; Move-Item -LiteralPath $dst -Destination "$dst.bad" -Force; $failed++; continue }
    Say "   ok    $name (hash verified)"
  } else { Say "   ok    $name (size only, no published hash)" }
  $done++
}
Say "== FIRMWARE DONE this pass: $done complete, $failed to retry, $skipped not hosted by Apple."
