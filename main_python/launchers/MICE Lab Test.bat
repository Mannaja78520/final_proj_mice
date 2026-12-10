@echo off
title MICE Lab Test
chcp 65001 >nul
rem Opens the MICE lab test menu (config/lab_tests.json). Double-click in the lab to start testing at once.
set "REPO=%~dp0../.."
cd /d "%REPO%"
python "%REPO%/tools/lab_menu.py"
echo.
pause
