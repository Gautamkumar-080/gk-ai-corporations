const { app, BrowserWindow } = require("electron");
const path = require("path");
const { spawn } = require("child_process");

let pyProc = null;

function startBackend() {
  const pyExe = path.join(__dirname, "..", ".venv", "Scripts", "python.exe");
  pyProc = spawn(pyExe, ["-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8000"], {
    cwd: path.join(__dirname, "..", "backend")
  });
}

function createWindow() {
  const win = new BrowserWindow({
    width: 1280,
    height: 820,
    title: "Gautam AI Corporation",
    webPreferences: { nodeIntegration: false, contextIsolation: true }
  });
  win.loadFile(path.join(__dirname, "..", "frontend", "index.html"));
}

app.whenReady().then(() => {
  startBackend();
  setTimeout(createWindow, 1800);
});

app.on("window-all-closed", () => {
  if (pyProc) pyProc.kill();
  if (process.platform !== "darwin") app.quit();
});
