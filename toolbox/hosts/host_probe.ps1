# Jailbird host probe (Windows). Read-only: changes nothing.
# Run in PowerShell:  powershell -ExecutionPolicy Bypass -File .\host_probe.ps1 > host_profile.json
# Output: one JSON object describing this computer for the environment resolver (resolve_env.py).

$ErrorActionPreference = 'SilentlyContinue'

function UninstallEntries {
    $paths = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*',
             'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*',
             'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*'
    Get-ItemProperty $paths | Where-Object { $_.DisplayName } |
        Select-Object DisplayName, DisplayVersion, Publisher, @{n='Hive';e={ if ($_.PSPath -match 'WOW6432Node') {'32-bit'} else {'64-bit-or-native'} }}
}

$os   = Get-CimInstance Win32_OperatingSystem
$cpu  = Get-CimInstance Win32_Processor | Select-Object -First 1
$apps = UninstallEntries
$apple = $apps | Where-Object { $_.Publisher -match 'Apple' -or $_.DisplayName -match 'iTunes|Apple Mobile Device|Apple Application Support|Bonjour' }

# iTunes executable version (most reliable)
$itExe = 'C:\Program Files\iTunes\iTunes.exe','C:\Program Files (x86)\iTunes\iTunes.exe' | Where-Object { Test-Path $_ } | Select-Object -First 1
$itVer = if ($itExe) { (Get-Item $itExe).VersionInfo.ProductVersion } else { $null }
$itStore = Get-AppxPackage -Name 'AppleInc.iTunes' | Select-Object -First 1   # Microsoft Store iTunes (no AMDS installer control)

# USB host controllers: AMD controllers are a known checkm8 failure cause
$usbCtl = Get-CimInstance Win32_USBController | Select-Object Name, Manufacturer, PNPDeviceID

# Apple USB devices present right now. VID 05AC. PID 1227 = DFU, 1281 = Recovery, 1222/1223 = WTF/DFU old, 12xx = normal mode
$appleUsb = Get-PnpDevice -PresentOnly | Where-Object { $_.InstanceId -match 'VID_05AC' } |
    Select-Object FriendlyName, Status, Class, InstanceId,
        @{n='Mode';e={
            if ($_.InstanceId -match 'PID_1227') {'DFU'}
            elseif ($_.InstanceId -match 'PID_1281') {'Recovery'}
            elseif ($_.InstanceId -match 'PID_122[23]') {'DFU (legacy WTF)'}
            elseif ($_.InstanceId -match 'PID_12[0-9A-F]{2}') {'Normal'}
            else {'Other'} }}

# libusbK / libusb-win32 / WinUSB filter drivers (needed by Zadig-based tools: Antares, PXLInstaller, ipwndfu ports)
$libusb = Get-PnpDevice | Where-Object { $_.Class -match 'libusbK|libusb|USB' -and ($_.FriendlyName -match 'libusb|WinUSB') } |
    Select-Object FriendlyName, Class, InstanceId

$amds = Get-Service -Name 'Apple Mobile Device Service' | Select-Object Name, Status, StartType
$def  = Get-MpComputerStatus | Select-Object RealTimeProtectionEnabled, AntivirusEnabled
$wsl  = (Get-Command wsl.exe) -ne $null
$hyperv = (Get-CimInstance Win32_ComputerSystem).HypervisorPresent
$py   = (& py -0p) 2>$null
$compat = Get-ItemProperty 'HKCU:\Software\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Layers' |
    Select-Object * -ExcludeProperty PS*

[ordered]@{
    probe_version = 1
    host_os       = 'windows'
    os_name       = $os.Caption
    os_version    = $os.Version
    os_build      = $os.BuildNumber
    os_arch       = $os.OSArchitecture
    cpu_vendor    = if ($cpu.Manufacturer -match 'AMD') {'amd'} elseif ($cpu.Manufacturer -match 'Intel') {'intel'} elseif ($cpu.Name -match 'Snapdragon|ARM') {'arm'} else {$cpu.Manufacturer}
    cpu_name      = $cpu.Name
    usb_controllers = $usbCtl
    usb_controller_vendors = @($usbCtl | ForEach-Object { if ($_.Name -match 'AMD') {'amd'} elseif ($_.Name -match 'Intel') {'intel'} elseif ($_.Name -match 'ASMedia') {'asmedia'} elseif ($_.Name -match 'Renesas|NEC') {'renesas'} else {'other'} }) | Select-Object -Unique
    itunes_exe_version = $itVer
    itunes_store_app   = [bool]$itStore
    apple_software     = $apple
    apple_mobile_device_service = $amds
    libusb_drivers     = $libusb
    defender           = $def
    wsl_available      = $wsl
    hypervisor_present = $hyperv
    python             = $py
    compat_layers      = $compat
    apple_usb_devices  = $appleUsb
    powershell_version = $PSVersionTable.PSVersion.ToString()
    probed_at          = (Get-Date).ToString('o')
} | ConvertTo-Json -Depth 5
