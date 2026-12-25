@echo off
cd /d "%~dp0"
if not exist "runtime\pythonw.exe" (
 echo Please extract the complete ZIP first.
 pause
 exit /b 1
)
start "" "%~dp0runtime\pythonw.exe" -B -X utf8 "%~dp0app\server.py"
