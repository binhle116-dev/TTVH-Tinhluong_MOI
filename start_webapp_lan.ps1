$ErrorActionPreference = "Stop"

$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$EnvFile = Join-Path $ProjectDir ".env"
$HostName = "0.0.0.0"
$Port = 8501
$LogDir = Join-Path $ProjectDir "logs"
$LogFile = Join-Path $LogDir "webapp-lan-startup.log"
$VenvDir = Join-Path $ProjectDir ".venv"
$PythonExe = Join-Path $VenvDir "Scripts\python.exe"
$RequirementsFile = Join-Path $ProjectDir "requirements.txt"
$InstallMarker = Join-Path $VenvDir ".requirements-installed"

if (Test-Path -LiteralPath $EnvFile) {
    Get-Content -LiteralPath $EnvFile | ForEach-Object {
        $line = $_.Trim()
        if (-not $line -or $line.StartsWith("#") -or -not $line.Contains("=")) {
            return
        }
        $parts = $line.Split("=", 2)
        $key = $parts[0].Trim()
        $value = $parts[1].Trim().Trim('"').Trim("'")
        if ($key -eq "APP_HOST" -and $value) {
            $script:HostName = $value
        }
        if ($key -eq "APP_PORT" -and $value) {
            $script:Port = [int]$value
        }
    }
}

$OpenHost = if ($HostName -eq "0.0.0.0") { "127.0.0.1" } else { $HostName }
$Url = "http://${OpenHost}:$Port/"

if (-not (Test-Path -LiteralPath $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
}

function Write-StartupLog {
    param([string]$Message)
    $stamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Add-Content -LiteralPath $LogFile -Value "$stamp - $Message" -Encoding UTF8
}

function Test-PortListening {
    param([int]$LocalPort)
    $listener = Get-NetTCPConnection -LocalPort $LocalPort -State Listen -ErrorAction SilentlyContinue
    return [bool]$listener
}

Set-Location -LiteralPath $ProjectDir
Write-StartupLog "Using project directory: $ProjectDir"

if (Test-PortListening -LocalPort $Port) {
    Write-StartupLog "Webapp already listening on port $Port. Opening $Url"
    Start-Process $Url
    exit 0
}

if (-not (Test-Path -LiteralPath $PythonExe)) {
    Write-StartupLog "Virtual environment not found. Creating .venv"
    python -m venv .venv
}

if (-not (Test-Path -LiteralPath $PythonExe)) {
    Write-StartupLog "Python executable not found after venv creation: $PythonExe"
    throw "Cannot find .venv Python executable."
}

$ShouldInstallRequirements = $false
if (Test-Path -LiteralPath $RequirementsFile) {
    if (-not (Test-Path -LiteralPath $InstallMarker)) {
        $ShouldInstallRequirements = $true
    } else {
        $requirementsTime = (Get-Item -LiteralPath $RequirementsFile).LastWriteTimeUtc
        $markerTime = (Get-Item -LiteralPath $InstallMarker).LastWriteTimeUtc
        $ShouldInstallRequirements = $requirementsTime -gt $markerTime
    }
}

if ($ShouldInstallRequirements) {
    Write-StartupLog "Installing requirements from requirements.txt"
    & $PythonExe -m pip install -U pip
    & $PythonExe -m pip install -r $RequirementsFile
    New-Item -ItemType File -Path $InstallMarker -Force | Out-Null
    Write-StartupLog "Requirements installed"
} else {
    Write-StartupLog "Requirements are already installed or requirements.txt is missing"
}

Write-StartupLog "Starting webapp on ${HostName}:$Port"
Start-Process -FilePath $PythonExe `
    -ArgumentList @("-m", "uvicorn", "webapp.main:app", "--host", $HostName, "--port", "$Port") `
    -WorkingDirectory $ProjectDir `
    -WindowStyle Hidden

for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 1
    if (Test-PortListening -LocalPort $Port) {
        Write-StartupLog "Webapp is listening on ${HostName}:$Port. Opening $Url"
        Start-Process $Url
        exit 0
    }
}

Write-StartupLog "Webapp did not start on port $Port"
throw "Webapp did not start on port $Port. Check $LogFile."
