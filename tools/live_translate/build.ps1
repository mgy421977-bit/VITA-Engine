$ErrorActionPreference = 'Stop'
python -m pip install --upgrade pip
python -m pip install -r tools/live_translate/requirements.txt
python -m pip install pyinstaller
python -m PyInstaller --noconfirm --clean --onefile --windowed --name VITA-LiveTranslate tools/live_translate/app.py
Write-Host "Built dist/VITA-LiveTranslate.exe"
