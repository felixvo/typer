# Install typer (Windows PowerShell):
#   irm https://raw.githubusercontent.com/felixvo/typer/main/install.ps1 | iex
$ErrorActionPreference = 'Stop'

$Repo = if ($env:TYPER_REPO) { $env:TYPER_REPO } else { 'felixvo/typer' }
$Parent = Join-Path $env:LOCALAPPDATA 'Programs'
$Dir = Join-Path $Parent 'typer'
$Url = "https://github.com/$Repo/releases/latest/download/typer-windows-x86_64.zip"
$Zip = Join-Path ([IO.Path]::GetTempPath()) "typer-$([guid]::NewGuid()).zip"

Write-Host "Downloading typer..."
Invoke-WebRequest -Uri $Url -OutFile $Zip -UseBasicParsing
try {
    if (Test-Path $Dir) {
        if (-not (Test-Path (Join-Path $Dir 'typer.exe'))) {
            throw "$Dir exists but isn't a typer install; not touching it"
        }
        Remove-Item -Recurse -Force $Dir
    }
    New-Item -ItemType Directory -Force -Path $Parent | Out-Null
    Expand-Archive -Path $Zip -DestinationPath $Parent -Force  # zip contains a typer\ folder
} finally {
    Remove-Item -Force $Zip -ErrorAction SilentlyContinue
}
Write-Host "Installed typer to $Dir"

$UserPath = [Environment]::GetEnvironmentVariable('Path', 'User')
if (-not $UserPath) { $UserPath = '' }
if (($UserPath -split ';') -notcontains $Dir) {
    $NewPath = if ($UserPath) { "$UserPath;$Dir" } else { $Dir }
    [Environment]::SetEnvironmentVariable('Path', $NewPath, 'User')
    $env:Path += ";$Dir"
    Write-Host "Added $Dir to your PATH. Open a new terminal if 'typer' isn't found."
}
Write-Host "Run it with: typer"
