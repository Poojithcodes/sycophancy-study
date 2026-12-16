@echo off
cd /d "%~dp0lab"
python -c "import urllib.request; assert b'Sycophancy Lab' in urllib.request.urlopen('http://127.0.0.1:8765/',timeout=2).read()" 2>nul
if not errorlevel 1 (
  start "" "http://127.0.0.1:8765/"
  exit /b
)
python server.py --open
if errorlevel 1 pause
