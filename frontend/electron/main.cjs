const { app, BrowserWindow } = require("electron");
const path = require("path");
const fs = require("fs");
const { spawn } = require("child_process");

const isDev = process.env.CYBERJARVIS_DEV === "1";
let backendProc = null;

function startBackend() {
  // In dev the backend is started manually (uvicorn reload). In production we
  // ship a self-contained, PyInstaller-frozen backend (resources/backend/
  // backend.exe) and launch it directly — no Python install required on the
  // target machine. A python run.py fallback is kept for flexibility.
  if (isDev) return;
  try {
    const backendDir = path.join(process.resourcesPath, "backend");
    const frozenExe = path.join(
      backendDir,
      process.platform === "win32" ? "backend.exe" : "backend"
    );

    if (fs.existsSync(frozenExe)) {
      backendProc = spawn(frozenExe, [], {
        cwd: backendDir,
        detached: false,
        stdio: "ignore",
        windowsHide: true,
      });
      backendProc.on("error", () => { backendProc = null; });
      return;
    }

    // Fallback: run from source with system Python (dev-style packaging).
    const script = path.join(backendDir, "run.py");
    if (!fs.existsSync(script)) return;
    const pythonCmd = process.platform === "win32" ? "python" : "python3";
    backendProc = spawn(pythonCmd, ["run.py"], {
      cwd: backendDir,
      detached: false,
      stdio: "ignore",
      windowsHide: true,
    });
    backendProc.on("error", () => { backendProc = null; });
  } catch (e) {
    backendProc = null;
  }
}

function stopBackend() {
  if (backendProc && !backendProc.killed) {
    try { backendProc.kill(); } catch (e) { /* no-op */ }
  }
  backendProc = null;
}

function createWindow() {
  const win = new BrowserWindow({
    width: 1280,
    height: 820,
    minWidth: 980,
    minHeight: 640,
    backgroundColor: "#03070d",
    title: "CyberJarvis",
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  win.removeMenu();

  if (isDev) {
    win.loadURL("http://localhost:5173");
  } else {
    win.loadFile(path.join(__dirname, "..", "dist", "index.html"));
  }
}

app.whenReady().then(() => {
  startBackend();
  createWindow();
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on("window-all-closed", () => {
  stopBackend();
  if (process.platform !== "darwin") app.quit();
});

app.on("before-quit", stopBackend);
