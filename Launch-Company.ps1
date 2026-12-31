$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectDir

$running = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue
if (-not $running) {
    Start-Process -FilePath "$ProjectDir\.venv\Scripts\python.exe" -ArgumentList "-m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000" -WindowStyle Hidden
    for ($i = 0; $i -lt 15; $i++) {
        Start-Sleep -Seconds 1
        if (Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue) { break }
    }
}

$Chrome = "C:\Program Files\Google\Chrome\Application\chrome.exe"
$Edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if (Test-Path $Chrome) { Start-Process $Chrome -ArgumentList "--app=http://127.0.0.1:8000" }
elseif (Test-Path $Edge) { Start-Process $Edge -ArgumentList "--app=http://127.0.0.1:8000" }
else { Start-Process "http://127.0.0.1:8000" }
