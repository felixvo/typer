# Install typer (Windows PowerShell):
#   irm https://raw.githubusercontent.com/YOUR_GITHUB_USERNAME/typer/main/install.ps1 | iex
$ErrorActionPreference = 'Stop'

$Repo = if ($env:TYPER_REPO) { $env:TYPER_REPO } else { 'YOUR_GITHUB_USERNAME/typer' }
$Dir = Join-Path $env:LOCALAPPDATA 'Programs\typer'
$Url = "https://github.com/$Repo/releases/latest/download/typer-windows-x86_64.exe"

New-Item -ItemType Directory -Force -Path $Dir | Out-Null
Write-Host "Downloading typer..."
Invoke-WebRequest -Uri $Url -OutFile (Join-Path $Dir 'typer.exe') -UseBasicParsing
Write-Host "Installed typer to $Dir\typer.exe"

$UserPath = [Environment]::GetEnvironmentVariable('Path', 'User')
if (-not $UserPath) { $UserPath = '' }
if (($UserPath -split ';') -notcontains $Dir) {
    $NewPath = if ($UserPath) { "$UserPath;$Dir" } else { $Dir }
    [Environment]::SetEnvironmentVariable('Path', $NewPath, 'User')
    $env:Path += ";$Dir"
    Write-Host "Added $Dir to your PATH. Open a new terminal if 'typer' isn't found."
}
Write-Host "Run it with: typer"
