# ARK wave 2, part 1: a source-code snapshot of every archived tool on GitHub (many tools publish no release files at all).
#   Saves layer4\github-src\<owner>__<repo>.zip. Safe to rerun: existing files are skipped. Uses no GitHub lookups, so no hourly limit.
$tb   = "$env:USERPROFILE\Downloads\jailbird-toolbox"
$out  = "$tb\layer4\github-src"
$curl = "$env:SystemRoot\System32\curl.exe"
New-Item -ItemType Directory -Force $out | Out-Null
$repos = '0xilis/openpwnage BrandonPlank/rootlessJB4 Coalfire-Research/iOS-11.1.2-15B202-Jailbreak KpwnZ/Def1nit3lyN0tAJa1lbr3akTool LinusHenze/Fugu LinusHenze/Fugu14 LukeZGD/EverPwnage NSSpiral/Blackb0x PsychoTea/OverCl0ck SongXiaoXi/sockH3lix TheRealClarity/wtfis dora2-iOS/ayakurume g1lbertJB/g1lbertJB pinauten/Fugu15 staturnzz/amethyst staturnzz/aquila theiphoneos1project/Antares tihmstar/jelbrekTime wh1te4ever/kfund palera1n/palera1n opa334/Dopamine opa334/TrollStore alfiecg24/TrollInstallerX LukeZGD/Legacy-iOS-Kit futurerestore/futurerestore Odyssey-Team/Odyssey Odyssey-Team/Taurine pwn20wndstuff/Undecimus 1Conan/tsschecker airsquared/blobsaver tihmstar/img4tool libimobiledevice-win32/imobiledevice-net Sileo/Sileo zbrateam/Zebra evelyneee/ellekit axi0mX/ipwndfu verygenericname/nathanlr JJTech0130/TrollRestore felix-pb/kfd checkra1n/pongoOS verygenericname/SSHRD_Script MatthewPierson/Vieux zzanehip/Deca5 rA9stuff/LeetDown LukeZGD/iOS-OTA-Downgrader roothide/Bootstrap roothide/Dopamine2-roothide 0x7ff/gaster theos/theos theos/sdks ProcursusTeam/Procursus libimobiledevice/libimobiledevice libimobiledevice/libirecovery libimobiledevice/idevicerestore' -split ' '
$ok = 0; $bad = 0
foreach ($r in $repos) {
  $dst = Join-Path $out (($r -replace '/', '__') + '.zip')
  if ((Test-Path -LiteralPath $dst) -and (Get-Item -LiteralPath $dst).Length -gt 0) { $ok++; continue }
  & $curl -L -f -sS --retry 3 -o "$dst.part" "https://github.com/$r/archive/HEAD.zip"
  if ($LASTEXITCODE -eq 0 -and (Test-Path -LiteralPath "$dst.part") -and (Get-Item -LiteralPath "$dst.part").Length -gt 0) {
    Move-Item -LiteralPath "$dst.part" -Destination $dst -Force
    "   got   $r  ({0:N1} MB)" -f ((Get-Item -LiteralPath $dst).Length / 1MB); $ok++
  } else { "   MISS  $r"; $bad++ }
}
"== SOURCES DONE. $ok of $($repos.Count) on disk, $bad missed."
