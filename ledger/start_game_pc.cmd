@echo off
setlocal EnableExtensions

:: Settings (temporary for this run only; ends when program exits)
set "LOCAL_IP=10.10.10.1"
set "PEER_IP=10.10.10.2"
set "PORT=5005"
set "FPS=10"
set "SCRIPT=hud_feed.py"
:: Cores 16..19 bitmask = (1<<16)+(1<<17)+(1<<18)+(1<<19) = 0xF0000
set "E_CORE_MASK=0xF0000"

echo === Z790 Game PC Pre-Flight Checks (Read-Only) ===

:: 1. Check direct Ethernet adapter status, link speed, and free RAM
powershell -NoProfile -Command ^
  "$ip = Get-NetIPAddress -IPAddress '%LOCAL_IP%' -AddressFamily IPv4 -ErrorAction SilentlyContinue;" ^
  "if (-not $ip) { Write-Host 'FAIL: Local IP %LOCAL_IP% not found on any port.'; exit 1 };" ^
  "$nic = Get-NetAdapter -InterfaceIndex $ip.InterfaceIndex -ErrorAction SilentlyContinue;" ^
  "if (-not $nic -or $nic.Status -ne 'Up') { Write-Host ('FAIL: Direct port ' + $nic.Name + ' is not Up (Status: ' + $nic.Status + ').'); exit 1 };" ^
  "$os = Get-CimInstance Win32_OperatingSystem;" ^
  "$freeGB = [math]::Round($os.FreePhysicalMemory / 1MB, 2);" ^
  "Write-Host ('OK: Port ' + $nic.Name + ' (' + $nic.InterfaceDescription + ') is Up at ' + $nic.LinkSpeed + ' | Free RAM: ' + $freeGB + ' GB');" ^
  "if ($freeGB -lt 2.0) { Write-Host 'FAIL: Less than 2.0 GB free physical memory.'; exit 1 }"
if errorlevel 1 (
    echo Stopping startup due to failed check.
    exit /b 1
)

:: 2. Ping Crew PC over the direct cable
ping -n 2 -w 500 %PEER_IP% >nul
if errorlevel 1 (
    echo FAIL: Crew PC at %PEER_IP% did not answer ping. Check cable or if Crew PC is awake.
    exit /b 1
)
echo OK: Crew PC %PEER_IP% answered ping.

:: 3. Check Python and script presence
where python >nul 2>&1
if errorlevel 1 (
    echo FAIL: python not found on PATH.
    exit /b 1
)
if not exist "%SCRIPT%" (
    echo FAIL: %SCRIPT% not found in %CD%.
    exit /b 1
)

echo Starting %SCRIPT% on E-cores 16-19 (mask %E_CORE_MASK%), BelowNormal priority, %FPS% FPS...
start "HUD_Sender" /affinity %E_CORE_MASK% /belownormal python "%SCRIPT%" --dest %PEER_IP% --port %PORT% --fps %FPS%
endlocal
