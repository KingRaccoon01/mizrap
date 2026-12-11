@echo off
chcp 65001 <nul >nul
cd /d "%~dp0"
echo ==== Mizrap kurulumu ====
echo.

rem --- 1) Python 3.10+ ara (Microsoft Store sahte "python" takma adina karsi gercekten calistirilir)
set "PY="
for %%C in ("py -3" "python") do if not defined PY (
  %%~C -c "import sys; sys.exit(0 if sys.version_info>=(3,10) else 1)" >nul 2>nul && set "PY=%%~C"
)
if not defined PY if exist "%LocalAppData%\Programs\Python\Python312\python.exe" set PY="%LocalAppData%\Programs\Python\Python312\python.exe"
if defined PY goto :py_var

echo Python 3.10 veya uzeri bulunamadi.
where winget >nul 2>nul
if errorlevel 1 (
  echo winget de yok. Python'u elle kurun: https://www.python.org/downloads/
  echo Kurulumda "Add python.exe to PATH" kutusunu isaretleyin, sonra bu dosyayi tekrar calistirin.
  goto :hata
)
set "C=H"
set /p C="Python 3.12 simdi kurulsun mu? (yaklasik 26 MB indirme) [E/H]: "
if /i not "%C%"=="E" (
  echo Python olmadan kurulum yapilamaz.
  goto :hata
)
winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
if not exist "%LocalAppData%\Programs\Python\Python312\python.exe" (
  echo Python kurulamadi. Elle kurun: https://www.python.org/downloads/
  goto :hata
)
rem Yeni PATH bu pencerede gorunmez; tam yolu kullaniyoruz.
set PY="%LocalAppData%\Programs\Python\Python312\python.exe"
:py_var
echo Python bulundu: %PY%

rem --- 2) ffmpeg
where ffmpeg >nul 2>nul
if not errorlevel 1 goto :ffmpeg_var
echo ffmpeg bulunamadi (ses dosyalarini okumak icin gerekli).
where winget >nul 2>nul
if errorlevel 1 (
  echo winget yok. ffmpeg'i elle kurun: https://www.gyan.dev/ffmpeg/builds/ ve PATH'e ekleyin.
  goto :hata
)
set "C=H"
set /p C="ffmpeg simdi kurulsun mu? (yaklasik 110 MB indirme) [E/H]: "
if /i not "%C%"=="E" (
  echo ffmpeg olmadan Mizrap calismaz.
  goto :hata
)
winget install -e --id Gyan.FFmpeg.Essentials --accept-package-agreements --accept-source-agreements
if errorlevel 1 (
  echo ffmpeg kurulamadi.
  goto :hata
)
set "YENI_FFMPEG=1"
:ffmpeg_var

rem --- 3) Sanal ortam ve paketler
if not exist ".venv\Scripts\python.exe" (
  echo Sanal ortam olusturuluyor...
  %PY% -m venv .venv
  if errorlevel 1 (
    echo Sanal ortam olusturulamadi.
    goto :hata
  )
)
echo Paketler indiriliyor (yaklasik 31 MB)...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
  echo Paketler kurulamadi. Internet baglantinizi kontrol edip tekrar deneyin.
  goto :hata
)

rem --- 4) Dogrulama
".venv\Scripts\python.exe" -c "import mizrap, numpy, onnxruntime, soundfile" 2>nul
if errorlevel 1 (
  echo Kurulum dogrulanamadi. Bu klasoru silip ZIP'i yeniden acmayi deneyin.
  goto :hata
)
echo.
echo Kurulum tamam. Baslat.bat ile acin.
if defined YENI_FFMPEG echo ffmpeg yeni kuruldu: bu pencereyi kapatin, sonra Baslat.bat dosyasini acin.
pause
exit /b 0

:hata
echo.
echo Kurulum tamamlanamadi.
pause
exit /b 1
