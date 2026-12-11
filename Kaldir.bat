@echo off
if "%~1"=="sil" goto :sil
rem chcp'nin girdisi <nul: yoksa yonlendirilmis girdiyi (set /p cevaplarini) yutuyor.
chcp 65001 <nul >nul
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
echo Proje klasoru (icindeki her sey, ornekler klasorundeki ses dosyalari dahil):
echo   "%ROOT%"
set "C=H"
set /p C="Bu klasor tamamen silinsin mi? [E/H, varsayilan H]: "
if /i not "%C%"=="E" (
  pause
  exit /b 0
)

rem Klasor kendi icindeki bat calisirken silinemez: bu dosyanin TEMP'teki kopyasi gecikmeli siler.
rem Yol dosyaya yazilmaz, ortam degiskeniyle gecer: start ile acilan pencere UTF-8 okumaz,
rem dosyaya yazilan Turkce karakterli yol bozulup silme sessizce basarisiz oluyordu.
set "MIZRAP_SIL=%ROOT%"
copy /y "%~f0" "%TEMP%\mizrap_sil.bat" >nul
if errorlevel 1 (
  echo HATA: gecici dosya yazilamadi, klasor silinmedi.
  pause
  exit /b 1
)
echo Silme yeni bir pencerede yapilacak; sonucu orada gorursunuz.
cd /d "%TEMP%"
start "Mizrap kaldirma" cmd /c ""%TEMP%\mizrap_sil.bat" sil"
exit /b 0

:guvenlik
echo Guvenlik kontrolu basarisiz: bu klasor bir Mizrap klasoru gibi gorunmuyor. Hicbir sey silinmedi.
pause
exit /b 1

rem --- TEMP'teki kopya burada calisir (Kaldir.bat sil)
:sil
ping -n 4 127.0.0.1 >nul
cd /d "%TEMP%"
set "ROOT=%MIZRAP_SIL%"
rem Ayni guvenlik kontrolleri: bos/kok yol ya da Mizrap klasoru degilse silme.
if "%ROOT%"=="" goto :sil_guvenlik
if "%ROOT:~-1%"==":" goto :sil_guvenlik
if not exist "%ROOT%\mizrap\__init__.py" goto :sil_guvenlik
if not exist "%ROOT%\Baslat.bat" goto :sil_guvenlik
echo Siliniyor: "%ROOT%"
rmdir /s /q "%ROOT%"
if exist "%ROOT%\" goto :sil_hata
echo Proje klasoru silindi.
ping -n 3 127.0.0.1 >nul
(goto) 2>nul & del "%~f0"

:sil_guvenlik
echo Guvenlik kontrolu basarisiz: "%ROOT%" bir Mizrap klasoru gibi gorunmuyor. Hicbir sey silinmedi.
pause
(goto) 2>nul & del "%~f0"

:sil_hata
echo HATA: klasor silinemedi ya da tamamen silinemedi:
echo   "%ROOT%"
echo Klasoru kullanan pencere/program varsa kapatip klasoru elle silin.
pause
(goto) 2>nul & del "%~f0"
