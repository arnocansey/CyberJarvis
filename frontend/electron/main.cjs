const { app, BrowserWindow, Tray, Menu, nativeImage } = require("electron");
const path = require("path");
const fs = require("fs");
const { spawn } = require("child_process");

const isDev = process.env.CYBERJARVIS_DEV === "1";
let backendProc = null;
let tray = null;
let mainWindow = null;

function startBackend() {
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

function createWindow(compact = false) {
  const win = new BrowserWindow({
    width: compact ? 420 : 1280,
    height: compact ? 640 : 820,
    minWidth: compact ? 360 : 980,
    minHeight: compact ? 480 : 640,
    backgroundColor: "#03070d",
    title: "CyberJarvis",
    alwaysOnTop: compact,
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  win.removeMenu();
  win.compactMode = compact;

  if (isDev) {
    win.loadURL(`http://localhost:5173${compact ? "?compact=1" : ""}`);
  } else {
    win.loadFile(path.join(__dirname, "..", "dist", "index.html"), {
      query: compact ? { compact: "1" } : undefined,
    });
  }

  mainWindow = win;

  win.on("close", (e) => {
    if (!app.isQuitting && tray) {
      e.preventDefault();
      win.hide();
    }
  });

  return win;
}

function createTray() {
  const iconPath = path.join(__dirname, "..", "build", "icon.ico");
  const icon = nativeImage.createFromPath(iconPath);
  tray = new Tray(icon.isEmpty() ? nativeImage.createEmpty() : icon);
  tray.setToolTip("CyberJarvis");

  const contextMenu = Menu.buildFromTemplate([
    {
      label: "Show HUD",
      click: () => {
        if (!mainWindow) createWindow(false);
        mainWindow.show();
        mainWindow.focus();
      },
    },
    {
      label: "Compact HUD",
      click: () => {
        if (mainWindow) mainWindow.close();
        createWindow(true);
        mainWindow.show();
      },
    },
    { type: "separator" },
    {
      label: "Quit",
      click: () => {
        app.isQuitting = true;
        app.quit();
      },
    },
  ]);
  tray.setContextMenu(contextMenu);
  tray.on("double-click", () => {
    if (mainWindow) {
      mainWindow.show();
      mainWindow.focus();
    } else {
      createWindow(false);
    }
  });
}

app.whenReady().then(() => {
  startBackend();
  createWindow(false);
  createTray();
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow(false);
  });
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") {
    /* keep tray alive on Windows */
  }
});

app.on("before-quit", () => {
  app.isQuitting = true;
  stopBackend();
});
