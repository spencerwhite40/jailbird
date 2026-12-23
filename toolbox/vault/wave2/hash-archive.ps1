# ARK: record a SHA-256 for every downloaded archive file, so each one can be verified and indexed.
#   Covers layer4\github, layer4\saurik and mega. Writes archive-hashes.tsv (sha256, bytes, path).
#   Read-only on the archive itself. Safe to stop and rerun: files already listed are skipped.
$tb  = "$env:USERPROFILE\Downloads\jailbird-toolbox"
$out = "$tb\archive-hashes.tsv"
$done = @{}
if (Test-Path $out) { foreach ($l in [IO.File]::ReadLines($out)) { $c = $l -split "`t"; if ($c.Count -ge 3) { $done[$c[2]] = 1 } } }
"== Hashing. Already recorded: $($done.Count) files"
$n = 0; $bytes = 0; $t0 = Get-Date
$w = New-Object IO.StreamWriter($out, $true, (New-Object Text.UTF8Encoding($false)))
try {
  foreach ($root in 'layer4\github', 'layer4\saurik', 'mega') {
    $base = Join-Path $tb $root
    if (-not (Test-Path $base)) { continue }
    "== $root"
    foreach ($f in (Get-ChildItem -LiteralPath $base -Recurse -File -Force)) {
      $rel = $f.FullName.Substring($tb.Length + 1)
      if ($done.ContainsKey($rel)) { continue }
      try { $h = (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLower() }
      catch { $h = 'ERROR'; "   could not read $rel" }
      $w.WriteLine("$h`t$($f.Length)`t$rel"); $n++; $bytes += $f.Length
      if ($n % 250 -eq 0) { $w.Flush(); "   {0} files, {1:N1} GB, {2:N0} min" -f $n, ($bytes / 1GB), ((Get-Date) - $t0).TotalMinutes }
    }
  }
} finally { $w.Close() }
"== HASHING DONE. $n new files, {0:N1} GB. Total recorded: $($done.Count + $n). You can close this window." -f ($bytes / 1GB)
