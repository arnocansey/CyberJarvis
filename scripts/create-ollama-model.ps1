# Create the custom CyberJarvis Ollama model
# Usage: .\scripts\create-ollama-model.ps1

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Modelfile = Join-Path $Root "backend\Modelfile"

if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
    Write-Error "Ollama is not installed or not on PATH. Install from https://ollama.com"
}

Write-Host "Pulling base model llama3.2:3b..."
ollama pull llama3.2:3b

Write-Host "Creating cyberjarvis model from Modelfile..."
ollama create cyberjarvis -f $Modelfile

Write-Host ""
Write-Host "Done. Set in backend/.env:"
Write-Host "  OLLAMA_MODEL=cyberjarvis"
Write-Host ""
ollama list | Select-String cyberjarvis
