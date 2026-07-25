$ErrorActionPreference = "Stop"

$InstallDir = Join-Path $env:LOCALAPPDATA "Unlimited-OCR-Web"
$Repository = "https://github.com/agraja38/Unlimited-OCR.git"

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw "Git is required. Install it from https://git-scm.com/download/win and run this command again."
}

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression
    $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
}

$Uv = Get-Command uv -ErrorAction SilentlyContinue
if (-not $Uv) {
    throw "uv was installed but could not be found. Open a new PowerShell window and run this command again."
}

if (Test-Path (Join-Path $InstallDir ".git")) {
    git -C $InstallDir pull --ff-only
} else {
    git clone $Repository $InstallDir
}

& $Uv.Source venv --python 3.12 (Join-Path $InstallDir ".venv")
$Python = Join-Path $InstallDir ".venv\Scripts\python.exe"
& $Uv.Source pip install --python $Python -e $InstallDir

Write-Host ""
Write-Host "Installed Unlimited OCR Web."
Write-Host "Launch it with: & `"$InstallDir\run-web.ps1`""
