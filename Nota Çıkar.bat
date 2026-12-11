@echo off
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python bulunamadi. Lutfen Python 3.11 kur: https://www.python.org/downloads/
  pause
  exit /b 1
)
python -m notacikar.arayuz
if errorlevel 1 pause
