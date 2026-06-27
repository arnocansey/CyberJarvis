# PyInstaller spec to freeze the CyberJarvis backend into a self-contained app.
# Build:  .\.venv\Scripts\pyinstaller.exe build_backend.spec --noconfirm --clean
from PyInstaller.utils.hooks import collect_all, collect_submodules

datas = []
binaries = []
hiddenimports = []

# Packages with native libs / data files that PyInstaller can't fully infer.
for pkg in [
    "faster_whisper",
    "ctranslate2",
    "onnxruntime",
    "av",
    "tokenizers",
    "huggingface_hub",
    "pyttsx3",
    "comtypes",
    "docx",
    "pypdf",
    "PIL",
    "nmap",
    "piper",
    "pvporcupine",
    "yara",
    "scapy",
    "langgraph",
    "langchain_core",
]:
    try:
        d, b, h = collect_all(pkg)
        datas += d
        binaries += b
        hiddenimports += h
    except Exception:
        pass

hiddenimports += collect_submodules("uvicorn")
hiddenimports += collect_submodules("cyberjarvis")
hiddenimports += [
    "win32timezone",
    "pyttsx3.drivers",
    "pyttsx3.drivers.sapi5",
    "anyio._backends._asyncio",
]

a = Analysis(
    ["run.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="backend",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="backend",
)
