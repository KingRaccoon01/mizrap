@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "ROOT=%~dp0"
set "ROOT=%ROOT:~0,-1%"

rem Guvenlik: dogru klasorde miyiz? (bos/kok yol ya da yanlis klasor ise dur)
if "%ROOT:~-1%"==":" goto :guvenlik
if not exist "mizrap\__init__.py" goto :guvenlik
if not exist "Baslat.bat" goto :guvenlik

echo ==== Mizrap kaldirma ====
echo Silinecekler: .venv (kurulan paketler), arayuz_cikti (uretilen notalar), __pycache__ klasorleri.
echo Python, ffmpeg ve sistem paketlerine DOKUNULMAZ (isterseniz Windows "Uygulamalar" bolumunden kaldirin).
set "C=H"
set /p C="Devam edilsin mi? [E/H, varsayilan H]: "
if /i not "%C%"=="E" (
  echo Iptal edildi.
  pause
  exit /b 0
)

if exist ".venv" rmdir /s /q ".venv"
if exist "arayuz_cikti" rmdir /s /q "arayuz_cikti"
for /d /r %%D in (__pycache__) do if exist "%%D" rmdir /s /q "%%D"
echo Mizrap'in kurdugu dosyalar silindi. Python ve ffmpeg yerinde duruyor.

echo.
set "C=H"
set /p C="Proje klasoru de silinsin mi? (ornekler icindeki ses dosyalari dahil) [E/H, varsayilan H]: "
if /i not "%C%"=="E" (
  pause
  exit /b 0
)

rem Klasor kendi icindeki bat calisirken silinemez: gecici bat gecikmeli siler.
set "TMPB=%TEMP%\mizrap_sil.bat"
> "%TMPB%" echo @echo off
>> "%TMPB%" echo ping -n 4 127.0.0.1 ^>nul
>> "%TMPB%" echo cd /d "%TEMP%"
>> "%TMPB%" echo rmdir /s /q "%ROOT%"
>> "%TMPB%" echo (goto) 2^>nul ^& del "%%~f0"
echo Proje klasoru birkac saniye icinde silinecek.
cd /d "%TEMP%"
start "" /min cmd /c "%TMPB%"
exit /b 0

:guvenlik
echo Guvenlik kontrolu basarisiz: bu klasor bir Mizrap klasoru gibi gorunmuyor. Hicbir sey silinmedi.
pause
exit /b 1
