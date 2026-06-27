"""Capture screen and optional OCR text extraction."""
from __future__ import annotations

import platform
import subprocess
import time
from pathlib import Path

from ..config import settings


def capture_screenshot(include_ocr: bool = True) -> dict:
    out_dir = settings.data_dir / "screenshots"
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S", time.gmtime())
    path = out_dir / f"screen_{ts}.png"

    if platform.system() == "Windows":
        try:
            from PIL import ImageGrab

            img = ImageGrab.grab()
            img.save(path)
        except Exception:
            ps = (
                f"Add-Type -AssemblyName System.Windows.Forms; "
                f"Add-Type -AssemblyName System.Drawing; "
                f"$bmp=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds; "
                f"$img=New-Object System.Drawing.Bitmap $bmp.Width,$bmp.Height; "
                f"$g=[System.Drawing.Graphics]::FromImage($img); "
                f"$g.CopyFromScreen($bmp.Location,[System.Drawing.Point]::Empty,$bmp.Size); "
                f"$img.Save('{path}'); $g.Dispose(); $img.Dispose()"
            )
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, timeout=20)
    else:
        try:
            from PIL import ImageGrab

            ImageGrab.grab().save(path)
        except Exception as exc:
            raise RuntimeError(f"Screenshot capture failed: {exc}") from exc

    ocr_text = ""
    if include_ocr and platform.system() == "Windows":
        ocr_text = _windows_ocr(path)
    return {
        "path": str(path),
        "size_bytes": path.stat().st_size if path.exists() else 0,
        "ocr_text": ocr_text[:4000] if ocr_text else None,
        "ocr_available": bool(ocr_text),
    }


def _windows_ocr(path: Path) -> str:
    ps = (
        f"$ErrorActionPreference='SilentlyContinue';"
        f"Add-Type -AssemblyName System.Runtime.WindowsRuntime;"
        f"$path='{path}';"
        f"if(-not (Test-Path $path)){{''; exit}};"
        f"try {{"
        f"  [Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime] | Out-Null;"
        f"  [Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime] | Out-Null;"
        f"  $file=[Windows.Storage.StorageFile]::GetFileFromPathAsync($path).GetAwaiter().GetResult();"
        f"  $stream=$file.OpenAsync([Windows.Storage.FileAccessMode]::Read).GetAwaiter().GetResult();"
        f"  $decoder=[Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream).GetAwaiter().GetResult();"
        f"  $bitmap=$decoder.GetSoftwareBitmapAsync().GetAwaiter().GetResult();"
        f"  $engine=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages();"
        f"  if($engine){{ ($engine.RecognizeAsync($bitmap).GetAwaiter().GetResult().Text) }}"
        f"}} catch {{ '' }}"
    )
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True, text=True, timeout=25,
        )
        return (proc.stdout or "").strip()
    except Exception:
        return ""
