const { app, BrowserWindow, Menu, shell, globalShortcut } = require("electron");
const { spawn, exec } = require("child_process");
const path = require("path");

const APP_URL = "http://127.0.0.1:8000";
const ROOT_DIR = path.join(__dirname, "..");
let mainWin = null;
let alwaysOnTop = false;

function restartBackendServer() {
  // Kill old port 8000 process and start fresh uvicorn
  const cmd = `powershell -NoProfile -Command "Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }; Start-Process -FilePath '${ROOT_DIR}\\.venv\\Scripts\\python.exe' -ArgumentList '-m uvicorn main:app --app-dir backend --host 0.0.0.0 --port 8000' -WorkingDirectory '${ROOT_DIR}' -WindowStyle Hidden"`;
  exec(cmd, () => {
    setTimeout(() => {
      if (mainWin && !mainWin.isDestroyed()) mainWin.loadURL(APP_URL);
    }, 2800);
  });
}

const RECOVERY_HTML = `data:text/html;charset=utf-8,${encodeURIComponent(`
<!DOCTYPE html>
<html lang="hi">
<head>
<meta charset="UTF-8" />
<title>Gautam AI — Reconnecting</title>
<style>
  body { margin:0; height:100vh; background:#050814; color:#fff; font-family:Segoe UI,sans-serif; display:flex; align-items:center; justify-content:center; }
  .card { background:#0b1124; border:1px solid #1e293b; border-radius:20px; padding:32px; max-width:440px; text-align:center; box-shadow:0 20px 50px rgba(0,0,0,.6); }
  h2 { margin:0 0 10px; font-size:20px; color:#38bdf8; }
  p { color:#94a3b8; font-size:13px; line-height:1.6; margin-bottom:20px; }
  .btns { display:flex; gap:10px; justify-content:center; flex-wrap:wrap; }
  button { border:none; border-radius:12px; padding:10px 18px; font-weight:700; cursor:pointer; font-size:13px; }
  .b1 { background:#10b981; color:#fff; }
  .b2 { background:#ef4444; color:#fff; }
  .b3 { background:#1e293b; color:#e2e8f0; }
</style>
</head>
<body>
  <div class="card">
    <h2>⚡ Gautam AI Server कनेक्ट हो रहा है...</h2>
    <p>बैकएंड सर्वर अभी रीस्टार्ट हो रहा है या बंद है। नीचे <b>Refresh</b> दबाएं या <b>F5</b> प्रेस करें — यह हर 4 सेकंड में अपने आप भी चेक करेगा।</p>
    <div class="btns">
      <button class="b1" onclick="window.location.href='${APP_URL}'">↻ Refresh Now</button>
      <button class="b3" onclick="window.open('https://gk-ai-corporation.web.app','_blank')">🌐 Open Cloud Web</button>
    </div>
  </div>
  <script>setTimeout(() => { window.location.href = "${APP_URL}"; }, 4000);</script>
</body>
</html>
`)}`;

function buildMenu() {
  const template = [
    {
      label: "↻ Refresh",
      click: () => { if (mainWin) mainWin.loadURL(APP_URL); }
    },
    {
      label: "⚡ AI Controls",
      submenu: [
        { label: "↻ Reload Page (F5)", accelerator: "F5", click: () => mainWin && mainWin.webContents.reload() },
        { label: "🔄 Hard Reload (Ctrl+Shift+R)", accelerator: "CmdOrCtrl+Shift+R", click: () => mainWin && mainWin.webContents.reloadIgnoringCache() },
        { type: "separator" },
        { label: "⚡ Restart Local AI Server", click: () => restartBackendServer() },
        {
          label: "📌 Always on Top (Pin Window)",
          type: "checkbox",
          checked: alwaysOnTop,
          click: (item) => {
            alwaysOnTop = item.checked;
            if (mainWin) mainWin.setAlwaysOnTop(alwaysOnTop);
          }
        },
        { type: "separator" },
        { label: "📱 Open Mobile Remote", click: () => shell.openExternal(`${APP_URL}/mobile`) },
        { label: "🌐 Open Live Firebase Web", click: () => shell.openExternal("https://gk-ai-corporation.web.app") },
        { type: "separator" },
        { label: "🔧 Developer Tools (F12)", accelerator: "F12", click: () => mainWin && mainWin.webContents.toggleDevTools() }
      ]
    },
    {
      label: "🔍 Zoom",
      submenu: [
        { role: "zoomIn" },
        { role: "zoomOut" },
        { role: "resetZoom" },
        { role: "togglefullscreen" }
      ]
    }
  ];
  Menu.setApplicationMenu(Menu.buildFromTemplate(template));
}

function createWindow() {
  mainWin = new BrowserWindow({
    width: 1360,
    height: 860,
    backgroundColor: "#050814",
    title: "GAUTAM AI CORPORATION — Virtual Company HQ",
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true
    }
  });

  buildMenu();

  // Right-click context menu everywhere (even if page is blank)
  mainWin.webContents.on("context-menu", () => {
    const ctx = Menu.buildFromTemplate([
      { label: "↻ Refresh Page", click: () => mainWin.loadURL(APP_URL) },
      { label: "🔄 Hard Reload", click: () => mainWin.webContents.reloadIgnoringCache() },
      { label: "⚡ Restart AI Server", click: () => restartBackendServer() },
      { type: "separator" },
      { role: "copy" },
      { role: "paste" },
      { type: "separator" },
      { label: "🔧 Inspect / DevTools", click: () => mainWin.webContents.toggleDevTools() }
    ]);
    ctx.popup();
  });

  // Never show blank white screen on load failure
  mainWin.webContents.on("did-fail-load", () => {
    if (mainWin && !mainWin.isDestroyed()) {
      mainWin.loadURL(RECOVERY_HTML);
    }
  });

  mainWin.loadURL(APP_URL);
}

app.whenReady().then(() => {
  createWindow();
  globalShortcut.register("F5", () => { if (mainWin) mainWin.loadURL(APP_URL); });
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});