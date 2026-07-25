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

$DesktopDir = [Environment]::GetFolderPath("Desktop")
if ($DesktopDir) {
    Copy-Item (Join-Path $InstallDir "Unlimited-OCR.html") (Join-Path $DesktopDir "Unlimited-OCR.html") -Force
    $Shell = New-Object -ComObject WScript.Shell
    $Shortcut = $Shell.CreateShortcut((Join-Path $DesktopDir "Unlimited OCR.lnk"))
    $Shortcut.TargetPath = Join-Path $InstallDir "run-web.cmd"
    $Shortcut.WorkingDirectory = $InstallDir
    $Shortcut.IconLocation = Join-Path $InstallDir "assets\Unlimited-OCR.ico"
    $Shortcut.Description = "Start Unlimited OCR and open the web app"
    $Shortcut.Save()
}

Write-Host ""
Write-Host "Installed Unlimited OCR Web."
Write-Host "Double-click `"$InstallDir\run-web.cmd`" to start it."
if ($DesktopDir) {
    Write-Host "Double-click `"$DesktopDir\Unlimited OCR.lnk`" to start the service and open the app."
}
