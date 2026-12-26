@echo off
setlocal EnableExtensions

:: Settings (temporary for this run only; ends when program exits)
set "LOCAL_IP=10.10.10.2"
set "PEER_IP=10.10.10.1"
set "PORT=5005"
set "FPS=10"
set "SCRIPT=crew_panel.py"

echo === Z170 Crew PC Pre-Flight Checks (Read-Only) ===

:: 1. Check direct Ethernet adapter status, link speed, and free RAM
powershell -NoProfile -Command ^
  "$ip = Get-NetIPAddress -IPAddress '%LOCAL_IP%' -AddressFamily IPv4 -ErrorAction SilentlyContinue;" ^
  "if (-not $ip) { Write-Host 'FAIL: Local IP %LOCAL_IP% not found on any port.'; exit 1 };" ^
  "$nic = Get-NetAdapter -InterfaceIndex $ip.InterfaceIndex -ErrorAction SilentlyContinue;" ^
  "if (-not $nic -or $nic.Status -ne 'Up') { Write-Host ('FAIL: Direct port ' + $nic.Name + ' is not Up (Status: ' + $nic.Status + ').'); exit 1 };" ^
  "$os = Get-CimInstance Win32_OperatingSystem;" ^
  "$freeGB = [math]::Round($os.FreePhysicalMemory / 1MB, 2);" ^
  "Write-Host ('OK: Port ' + $nic.Name + ' (' + $nic.InterfaceDescription + ') is Up at ' + $nic.LinkSpeed + ' | Free RAM: ' + $freeGB + ' GB');" ^
  "if ($freeGB -lt 1.5) { Write-Host 'FAIL: Less than 1.5 GB free physical memory.'; exit 1 }"
if errorlevel 1 (
    echo Stopping startup due to failed check.
    exit /b 1
)

:: 2. Ping Game PC over the direct cable
ping -n 2 -w 500 %PEER_IP% >nul
if errorlevel 1 (
    echo FAIL: Game PC at %PEER_IP% did not answer ping. Check cable or if Game PC is awake.
    exit /b 1
)
echo OK: Game PC %PEER_IP% answered ping.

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

echo Starting %SCRIPT% at AboveNormal priority across all 4 cores, %FPS% FPS...
start "Crew_Bridge" /abovenormal python "%SCRIPT%" --bind %LOCAL_IP% --peer %PEER_IP% --port %PORT% --fps %FPS%
endlocal
