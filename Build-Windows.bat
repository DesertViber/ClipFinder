@echo off
setlocal
cd /d "%~dp0"
py -3.12 -m venv .buildvenv || goto fail
.buildvenv\Scripts\python.exe -m pip install -r requirements.txt pyinstaller || goto fail
.buildvenv\Scripts\python.exe -m PyInstaller --noconfirm --clean --windowed --onedir --name ClipFinder --icon assets\ClipFinder.ico --add-data "assets;assets" --collect-all imageio_ffmpeg --collect-all pyaudiowpatch --collect-all yt_dlp --collect-all pygame --collect-all send2trash app.py || goto fail
if not exist dist\ClipFinder\ClipFinder.exe goto fail
 echo Build complete. Test dist\ClipFinder\ClipFinder.exe before distribution.
pause
exit /b 0
:fail
echo Build failed. Review the output above.
pause
exit /b 1
