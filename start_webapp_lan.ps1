$ErrorActionPreference = "SilentlyContinue"

$ProjectDir = "C:\Users\TTVH-LeThanhBinh\Documents\New project"
$Url = "http://10.47.33.10:8501/"
$Port = 8501
$LogDir = Join-Path $ProjectDir "logs"
$LogFile = Join-Path $LogDir "webapp-startup.log"

if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
}

function Write-StartupLog {
    param([string]$Message)
    $stamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Add-Content -Path $LogFile -Value "$stamp - $Message" -Encoding UTF8
}

Set-Location $ProjectDir

$listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if (-not $listener) {
    Write-StartupLog "Starting webapp on 0.0.0.0:$Port"
    Start-Process -FilePath "python" `
        -ArgumentList @("-m", "uvicorn", "webapp.main:app", "--host", "0.0.0.0", "--port", "$Port") `
        -WorkingDirectory $ProjectDir `
        -WindowStyle Hidden

    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Seconds 1
        $listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
        if ($listener) {
            break
        }
    }
} else {
    Write-StartupLog "Webapp already listening on port $Port"
}

if (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) {
    Write-StartupLog "Opening $Url"
    Start-Process $Url
} else {
    Write-StartupLog "Webapp did not start on port $Port"
}
