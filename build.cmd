@echo off
setlocal
pushd "%~dp0" || exit /b 1
python -m PyInstaller --onedir --windowed --name RealESRGAN-GUI ^
    --icon "assets\butterfly.ico" ^
    --add-data "assets;assets" --add-data "locales;locales" ^
    --collect-data customtkinter --collect-data ctkmessagebox3 ^
    --collect-data tkinterdnd2 main.py
set "result=%errorlevel%"
popd
exit /b %result%
