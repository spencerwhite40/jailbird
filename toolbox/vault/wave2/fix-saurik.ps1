# ARK: re-download the 19 Saurik packages that were cut off when the download windows were closed.
# Each was found by checking the package's internal structure against its file size.
$tb   = "$env:USERPROFILE\Downloads\jailbird-toolbox"
$dir  = "$tb\layer4\saurik\debs"
$curl = "$env:SystemRoot\System32\curl.exe"
$files = @'
python_2.5.1-1_darwin-arm.deb
python_2.5.1-2_darwin-arm.deb
python_2.5.1-4_iphoneos-arm.deb
python_2.5.1-5p_iphoneos-arm.deb
python_2.5.1-5_darwin-arm.deb
python_2.5.1-5_iphoneos-arm.deb
python_2.5.1-6_darwin-arm.deb
python_2.5.1-7_darwin-arm.deb
python_2.5.1-8_darwin-arm.deb
python_2.5.1-9__darwin-arm.deb
rhino_1.6R7-1_iphoneos-arm.deb
rhino_1.6R7-2_darwin-arm.deb
samba_3.2.7-1_iphoneos-arm.deb
samba_3.2.7-2_iphoneos-arm.deb
samba_3.2.7-3_iphoneos-arm.deb
samba_3.2.7-4_iphoneos-arm.deb
system-cmds_433.4-11_iphoneos-arm.deb
system-cmds_433.4-12_iphoneos-arm.deb
system-cmds_433.4-7_iphoneos-arm.deb
'@ -split "`r?`n" | Where-Object { $_ }
$ok = 0
foreach ($f in $files) {
  $tmp = "$dir\$f.new"
  & $curl -L -f -sS --retry 3 -A 'Telesphoreo APT-HTTP/1.0.592' -o $tmp "https://apt.saurik.com/debs/$f"
  if ($LASTEXITCODE -eq 0 -and (Test-Path -LiteralPath $tmp) -and (Get-Item -LiteralPath $tmp).Length -gt (Get-Item -LiteralPath "$dir\$f").Length) {
    Move-Item -LiteralPath $tmp -Destination "$dir\$f" -Force
    "   fixed  $f  ({0:N0} bytes)" -f (Get-Item -LiteralPath "$dir\$f").Length; $ok++
  } else {
    "   FAILED $f (kept the old copy)"
    if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force }
  }
}
"== DONE. $ok of $($files.Count) packages re-downloaded. You can close this window."
