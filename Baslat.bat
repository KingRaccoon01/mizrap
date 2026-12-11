@echo off
chcp 65001 <nul >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Once Kurulum.bat dosyasini calistirin.
  pause
  exit /b 1
)
where ffmpeg >nul 2>nul
if errorlevel 1 (
  echo ffmpeg bulunamadi. Kurulum.bat ile ffmpeg kurduysaniz bu pencereyi kapatip
  echo bilgisayari yeniden baslatin ya da Baslat.bat dosyasini yeniden acin.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m mizrap.arayuz
if errorlevel 1 pause
