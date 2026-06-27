# Code signing & auto-update (CyberJarvis)

## Windows code signing

The NSIS installer is **unsigned** by default. Windows SmartScreen may warn on first run.

To sign the installer you need an Authenticode certificate (EV recommended for immediate SmartScreen trust):

1. Obtain a code signing certificate (.pfx)
2. Set environment variables before `npm run dist`:

```powershell
$env:CSC_LINK = "C:\path\to\cert.pfx"
$env:CSC_KEY_PASSWORD = "your-password"
cd frontend
npm run dist
```

Alternatively configure `win.certificateFile` in `frontend/package.json` under `build.win`.

## Auto-update (electron-updater)

The app includes a stub auto-update check when packaged. To enable updates:

1. Publish releases to GitHub Releases or an S3/static URL
2. Set in `frontend/package.json`:

```json
"build": {
  "publish": [{ "provider": "github", "owner": "YOUR_ORG", "repo": "CyberJarvis" }]
}
```

3. Bump `version` in `frontend/package.json` for each release
4. Users on packaged builds receive update notifications via the tray menu

Without `publish` configured, update checks are skipped silently.
