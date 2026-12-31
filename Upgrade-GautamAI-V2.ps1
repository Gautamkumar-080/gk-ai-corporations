$ErrorActionPreference = "Stop"

$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectDir

$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$BackupDir = Join-Path (Split-Path -Parent $ProjectDir) ("Gautam-AI-Corporation_backup_" + $Timestamp)
$LaunchScript = Join-Path $ProjectDir "Launch-Company.ps1"

if (-not (Test-Path $LaunchScript)) {
    throw "Launch-Company.ps1 is required and was not found."
}

$LaunchHashBefore = (Get-FileHash $LaunchScript -Algorithm SHA256).Hash

Write-Host "Creating pre-upgrade backup: $BackupDir" -ForegroundColor Cyan
$RobocopyLog = Join-Path $env:TEMP ("gautam-ai-backup-" + $Timestamp + ".log")
& robocopy $ProjectDir $BackupDir /E /COPY:DAT /DCOPY:T /R:1 /W:1 /XJ *> $RobocopyLog
if ($LASTEXITCODE -ge 8) {
    throw "Backup failed with robocopy exit code $LASTEXITCODE."
}

if (-not (Test-Path (Join-Path $BackupDir "Launch-Company.ps1"))) {
    throw "Backup verification failed."
}

Write-Host "Preserving database, API settings, and existing application files." -ForegroundColor Cyan

if (-not (Test-Path (Join-Path $ProjectDir ".venv\Scripts\python.exe"))) {
    throw "Existing virtual environment not found. Run Install-GautamAI.ps1 first."
}

Write-Host "Updating Python dependencies..." -ForegroundColor Yellow
& (Join-Path $ProjectDir ".venv\Scripts\python.exe") -m pip install --upgrade pip
& (Join-Path $ProjectDir ".venv\Scripts\python.exe") -m pip install -r (Join-Path $ProjectDir "backend\requirements.txt")
if ($LASTEXITCODE -ne 0) { throw "Python dependency update failed." }

if (Get-Command npm -ErrorAction SilentlyContinue) {
    Write-Host "Updating Electron dependencies..." -ForegroundColor Yellow
    npm install
    if ($LASTEXITCODE -ne 0) { throw "Electron dependency update failed." }
}
else {
    Write-Warning "npm was not found; Electron dependencies were not updated."
}

Write-Host "Validating Python sources..." -ForegroundColor Yellow
& (Join-Path $ProjectDir ".venv\Scripts\python.exe") -m compileall -q (Join-Path $ProjectDir "backend")
if ($LASTEXITCODE -ne 0) { throw "Python source validation failed." }

Write-Host "Validating database integrity..." -ForegroundColor Yellow
$Database = Join-Path $ProjectDir "data\gautam_ai.db"
if (Test-Path $Database) {
    & (Join-Path $ProjectDir ".venv\Scripts\python.exe") -c "import sqlite3,sys; p=sys.argv[1]; c=sqlite3.connect(p); r=c.execute('PRAGMA integrity_check').fetchone()[0]; c.close(); assert r == 'ok', r" $Database
    if ($LASTEXITCODE -ne 0) { throw "Database integrity check failed." }
}

$LaunchHashAfter = (Get-FileHash $LaunchScript -Algorithm SHA256).Hash
if ($LaunchHashBefore -ne $LaunchHashAfter) {
    throw "Launch-Company.ps1 changed unexpectedly during upgrade."
}

Write-Host "`nUpgrade validation complete." -ForegroundColor Green
Write-Host "Backup: $BackupDir"
Write-Host "Launch-Company.ps1 SHA256 unchanged: $LaunchHashAfter"
Write-Host "Existing database and API settings were not deleted or recreated."
