@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo === AUTO CLAIM: dong goi exe va file cai dat ===
echo.

py -3 -m pip install --upgrade pyinstaller openpyxl pdfplumber PyPDF2 pillow
if errorlevel 1 (
  echo Khong cai duoc thu vien Python. Dung lai.
  exit /b 1
)

if not exist "build" mkdir "build"
if not exist "dist" mkdir "dist"

echo.
echo === PyInstaller: tao AutoClaim.exe ===
py -3 -m PyInstaller --noconfirm --clean --windowed --onefile ^
  --name AutoClaim ^
  --icon "%~dp0tkb.ico" ^
  --distpath "build\exe" ^
  --workpath "build\work" ^
  --specpath "build" ^
  --hidden-import autoclaim_core ^
  --hidden-import ot_claim ^
  --hidden-import win32com ^
  --hidden-import win32com.client ^
  --hidden-import openpyxl ^
  --hidden-import pdfplumber ^
  --hidden-import PyPDF2 ^
  --hidden-import PIL ^
  --hidden-import PIL.Image ^
  --hidden-import PIL.ImageOps ^
  --collect-all pdfplumber ^
  --collect-all PyPDF2 ^
  "AutoClaim.pyw"
if errorlevel 1 (
  echo PyInstaller that bai. Dung lai.
  exit /b 1
)

set "ISCC="
if exist "%LocalAppData%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LocalAppData%\Programs\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"

if "%ISCC%"=="" (
  echo.
  echo === Cai Inno Setup (dung de tao file Setup.exe) ===
  winget install --id JRSoftware.InnoSetup -e --accept-package-agreements --accept-source-agreements
  if exist "%LocalAppData%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LocalAppData%\Programs\Inno Setup 6\ISCC.exe"
  if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
  if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
)

if "%ISCC%"=="" (
  echo Khong thay Inno Setup. Cai tay tu https://jrsoftware.org/isinfo.php roi chay lai build.bat
  exit /b 1
)

echo.
echo === Chuan bi file cho Inno (tranh Excel khoa Template) ===
if not exist "build\pack" mkdir "build\pack"
copy /Y "Template_Claim.xlsx" "build\pack\Template_Claim.xlsx"
if errorlevel 1 (
  echo Khong copy duoc Template_Claim.xlsx. Dong Excel roi chay lai.
  exit /b 1
)
copy /Y "OT Form.docx" "build\pack\OT Form.docx"
if errorlevel 1 (
  echo Khong copy duoc OT Form.docx. Dong Word roi chay lai.
  exit /b 1
)
py -3 -c "from pathlib import Path; Path(r'build\pack\settings.dat').write_text('LOCATION=\nSOURCE_DIR=\nOUTPUT_DIR=\nALLOWANCE=120000\nOVERNIGHT=160000\nSETUP_DONE=\nSTAFF_NAME=\nSTAFF_NAME_VI=\nSTAFF_NAME_EN=\nEMP_CODE=\nACCOUNT=\nBANK=\nBRANCH=\nPDF_DATE_FORMAT=dd/mm/yyyy\n', encoding='utf-8')"
if errorlevel 1 (
  echo Khong tao duoc settings.dat trong.
  exit /b 1
)

echo.
echo === Inno Setup: tao AutoClaim_Setup.exe ===
"%ISCC%" "installer.iss"
if errorlevel 1 (
  echo Bien dich bo cai that bai.
  exit /b 1
)

echo.
echo Xong. File cai dat:
echo   %cd%\dist\AutoClaim_Setup.exe
echo Double-click file do de cai app (kem template, icon, settings).
exit /b 0
