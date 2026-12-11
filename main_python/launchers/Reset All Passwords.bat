@echo off
title MICE - Reset All Passwords
rem A forgotten password. Run this ON THE PC that holds the apps; Windows asks for administrator rights.
rem It puts the hub and the installed partner apps back on their factory login. Never over the network.
net session >nul 2>&1 || (powershell -NoProfile -Command "Start-Process -Verb RunAs -FilePath '%~f0'" & exit /b)
set "REPO=%~dp0../.."
echo.
python "%REPO%/tools/reset_passwords.py"
echo.
pause
