@echo off
ver
py -0p
git --version
code --version
powershell -NoProfile -Command "[math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB,1)"
echo Last value is installed RAM in GB.
pause
