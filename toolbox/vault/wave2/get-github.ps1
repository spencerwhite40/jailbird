# ARK: every release asset of every archived tool on GitHub -> layer4\github\<owner>__<repo>\<tag>\<file>
# Safe to rerun: files already on disk with the right size are skipped.
# If GitHub refuses the listing (403 = hourly limit for this network), the last good list on disk is used instead.
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$ProgressPreference = 'SilentlyContinue'
$tb   = "$env:USERPROFILE\Downloads\jailbird-toolbox"
$out  = "$tb\layer4"
$curl = "$env:SystemRoot\System32\curl.exe"
$list = "$out\github-assets.tsv"
$good = "$out\github-assets.good.tsv"
New-Item -ItemType Directory -Force "$out\github" | Out-Null
function Safe([string]$s) { ([uri]::UnescapeDataString($s) -replace ':', '%3A') -replace '[*?"<>|]', '_' }
function Fwd([string]$s) { $s -replace '\\', '/' }
function TagOf([string]$url) { if ($url -match '/releases/download/([^/]+)/') { [uri]::UnescapeDataString($Matches[1]) } else { 'untagged' } }

$repos = '0xilis/openpwnage BrandonPlank/rootlessJB4 Coalfire-Research/iOS-11.1.2-15B202-Jailbreak KpwnZ/Def1nit3lyN0tAJa1lbr3akTool LinusHenze/Fugu LinusHenze/Fugu14 LukeZGD/EverPwnage NSSpiral/Blackb0x PsychoTea/OverCl0ck SongXiaoXi/sockH3lix TheRealClarity/wtfis dora2-iOS/ayakurume g1lbertJB/g1lbertJB pinauten/Fugu15 staturnzz/amethyst staturnzz/aquila theiphoneos1project/Antares tihmstar/jelbrekTime wh1te4ever/kfund palera1n/palera1n opa334/Dopamine opa334/TrollStore alfiecg24/TrollInstallerX LukeZGD/Legacy-iOS-Kit futurerestore/futurerestore Odyssey-Team/Odyssey Odyssey-Team/Taurine pwn20wndstuff/Undecimus 1Conan/tsschecker airsquared/blobsaver tihmstar/img4tool libimobiledevice-win32/imobiledevice-net Sileo/Sileo zbrateam/Zebra evelyneee/ellekit axi0mX/ipwndfu verygenericname/nathanlr JJTech0130/TrollRestore felix-pb/kfd checkra1n/pongoOS verygenericname/SSHRD_Script MatthewPierson/Vieux zzanehip/Deca5 rA9stuff/LeetDown LukeZGD/iOS-OTA-Downgrader roothide/Bootstrap roothide/Dopamine2-roothide' -split ' '

"== GitHub: listing releases of $($repos.Count) repos..."
$assets = New-Object System.Collections.ArrayList
$failed = 0
foreach ($r in $repos) {
  $page = 1
  do {
    $rels = @()
    try { $rels = @(Invoke-RestMethod "https://api.github.com/repos/$r/releases?per_page=100&page=$page" -Headers @{ 'User-Agent' = 'ark-archive' } -TimeoutSec 60 | ForEach-Object { $_ }) }
    catch { "  miss $r  $($_.Exception.Message)"; $failed++; break }
    foreach ($rel in $rels) { foreach ($a in $rel.assets) {
      [void]$assets.Add([pscustomobject]@{ repo = $r; tag = [string]$rel.tag_name; name = [string]$a.name; size = [int64]$a.size; digest = [string]$a.digest; url = [string]$a.browser_download_url }) } }
    $page++
  } while ($rels.Count -eq 100 -and $page -le 30)
}

if ($failed -eq 0 -and $assets.Count -gt 0) {
  $assets | ForEach-Object { "{0}`t{1}`t{2}`t{3}`t{4}`t{5}" -f $_.repo, $_.tag, $_.name, $_.size, $_.digest, $_.url } | Set-Content $list -Encoding UTF8
  "== GitHub: fresh list saved ($($assets.Count) files)"
} else {
  $src = if (Test-Path $good) { $good } else { $list }
  "== GitHub would not give the full list ($failed repos refused). Using the saved list: $src"
  "   (GitHub allows about 60 lookups an hour per network. Run this again in an hour for the complete list.)"
  $assets = New-Object System.Collections.ArrayList
  foreach ($line in (Get-Content $src -Encoding UTF8)) {
    $c = $line.TrimStart([char]0xFEFF) -split "`t"
    if ($c.Count -lt 6 -or -not $c[5]) { continue }
    [void]$assets.Add([pscustomobject]@{ repo = $c[0]; tag = (TagOf $c[5]); name = $c[2]; size = [int64]$c[3]; digest = $c[4]; url = $c[5] })
  }
}

$cfg = "$out\github.curl.txt"; $n = 0; $bytes = 0
$sb = New-Object System.Text.StringBuilder
foreach ($a in ($assets | Sort-Object size)) {
  $local = Join-Path "$out\github" ((Safe ($a.repo -replace '/', '__')) + '\' + (Safe ($a.tag -replace '/', '_')) + '\' + (Safe $a.name))
  if ((Test-Path -LiteralPath $local) -and (Get-Item -LiteralPath $local).Length -eq $a.size) { continue }
  [void]$sb.AppendLine("url = `"$($a.url)`""); [void]$sb.AppendLine("output = `"$(Fwd $local)`""); $n++; $bytes += $a.size
}
[IO.File]::WriteAllText($cfg, $sb.ToString(), (New-Object Text.UTF8Encoding($false)))
"== GitHub: $($assets.Count) release files in the list, $n to download ({0:N1} GB), smallest first" -f ($bytes / 1GB)
"   Downloading now. This window stays quiet until it finishes. That is normal."
if ($n) { & $curl --parallel --parallel-max 8 -L -f -sS --retry 3 --create-dirs -K $cfg 2>&1 | Select-Object -Last 15 }
"== GITHUB DONE. $((Get-ChildItem "$out\github" -Recurse -File).Count) files on disk under layer4\github"
