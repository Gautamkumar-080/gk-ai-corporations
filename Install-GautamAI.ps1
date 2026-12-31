$ErrorActionPreference = "Stop"
Write-Host "=== Gautam AI Corporation Installer ===" -ForegroundColor Cyan

if (-not (Get-Command python -ErrorAction SilentlyContinue)) { Write-Error "Python install nahi hai. Kripya python.org se Python 3.11+ install karein." }
if (-not (Get-Command node -ErrorAction SilentlyContinue)) { Write-Error "Node.js install nahi hai. Kripya nodejs.org se Node.js LTS install karein." }

Write-Host "[1/4] Python Virtual Environment ban raha hai..." -ForegroundColor Yellow
if (-not (Test-Path ".venv")) { python -m venv .venv }

Write-Host "[2/4] Python packages install ho rahe hain (FastAPI, faster-whisper, edge-tts)..." -ForegroundColor Yellow
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

Write-Host "[3/4] Electron Desktop packages install ho rahe hain..." -ForegroundColor Yellow
npm install

Write-Host "[4/4] Desktop Shortcut ban raha hai..." -ForegroundColor Yellow
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut("$env:USERPROFILE\Desktop\Gautam AI Corporation.lnk")
$Shortcut.TargetPath = "powershell.exe"
$Shortcut.Arguments = "-NoExit -Command `"cd '$PWD'; npm start`""
$Shortcut.WorkingDirectory = "$PWD"
$Shortcut.Save()

Write-Host "`nSetup Complete! App start karne ke liye 'npm start' chalayein." -ForegroundColor Green
