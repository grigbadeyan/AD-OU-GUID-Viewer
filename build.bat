@echo off
rem Builds dist\OUGuidViewer\OUGuidViewer.exe with the app icon.
cd /d "%~dp0"
python -m pip install --upgrade pyinstaller || goto :error
python -m PyInstaller --noconfirm --clean --onedir --noupx --windowed ^
    --name OUGuidViewer ^
    --icon assets\app.ico ^
    --add-data "assets;assets" ^
    main.py || goto :error
echo.
echo Done: dist\OUGuidViewer\OUGuidViewer.exe
goto :eof
:error
echo Build failed.
exit /b 1
