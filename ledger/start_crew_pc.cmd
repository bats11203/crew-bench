@echo off
setlocal EnableExtensions

:: Settings (temporary for this run only; ends when program exits)
set "PYTHON_EXE=C:\Python311\python.exe"
set "LOCAL_IP=10.10.10.2"
set "PEER_IP=10.10.10.1"
set "PORT=5005"
set "FPS=10"
set "SCRIPT=%~dp0hud_feed.py"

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

:: 3. Verify explicit Python executable has cv2 and numpy
if not exist "%PYTHON_EXE%" (
    echo FAIL: Python executable not found at "%PYTHON_EXE%". Update PYTHON_EXE at the top of this file.
    exit /b 1
)
"%PYTHON_EXE%" -c "import cv2, numpy" >nul 2>&1
if errorlevel 1 (
    echo FAIL: "%PYTHON_EXE%" failed to import cv2 and numpy.
    exit /b 1
)
echo OK: Python verified with cv2 and numpy.

:: 4. Check hud_feed.py in %~dp0
if not exist "%SCRIPT%" (
    echo FAIL: %SCRIPT% not found.
    exit /b 1
)

echo Starting hud_feed.py receive at AboveNormal priority across all 4 cores, %FPS% FPS...
start "HUD_Receiver" /abovenormal "%PYTHON_EXE%" "%SCRIPT%" receive --bind %LOCAL_IP% --port %PORT% --fps %FPS%
endlocal
