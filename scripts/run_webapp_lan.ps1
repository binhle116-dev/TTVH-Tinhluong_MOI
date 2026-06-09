$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path -Parent $scriptDir
Set-Location $repoRoot

$pythonExe = Join-Path $repoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $pythonExe)) {
    Write-Error "Khong tim thay Python virtualenv tai .venv\Scripts\python.exe"
}

$envPath = Join-Path $repoRoot ".env"
$appPort = 8501
$appHost = "0.0.0.0"

if (Test-Path $envPath) {
    foreach ($line in Get-Content $envPath) {
        $trimmed = $line.Trim()
        if (-not $trimmed -or $trimmed.StartsWith("#") -or -not $trimmed.Contains("=")) {
            continue
        }

        $parts = $trimmed.Split("=", 2)
        $key = $parts[0].Trim()
        $value = $parts[1].Trim().Trim('"').Trim("'")

        switch ($key) {
            "APP_PORT" {
                $parsedPort = 0
                if ([int]::TryParse($value, [ref]$parsedPort) -and $parsedPort -gt 0) {
                    $appPort = $parsedPort
                }
            }
            "APP_HOST" {
                if ($value) {
                    $appHost = $value
                }
            }
        }
    }
}

if ($appHost -ne "0.0.0.0") {
    Write-Host "APP_HOST trong .env la '$appHost', nhung script se ep dung 0.0.0.0 de mo LAN." -ForegroundColor Yellow
    $appHost = "0.0.0.0"
}

Write-Host "Kiem tra import webapp.main..." -ForegroundColor Cyan
& $pythonExe -c "import webapp.main; print('import ok')"
if ($LASTEXITCODE -ne 0) {
    Write-Error "Import webapp.main that bai."
}

$lanIp = $null
try {
    $lanCandidates = Get-NetIPAddress -AddressFamily IPv4 -PrefixOrigin Dhcp,Manual |
        Where-Object {
            $_.IPAddress -notlike "127.*" -and
            $_.IPAddress -notlike "169.254.*"
        } |
        Sort-Object InterfaceMetric
    if ($lanCandidates) {
        $lanIp = $lanCandidates[0].IPAddress
    }
} catch {
    $lanIp = $null
}

Write-Host ""
Write-Host "Webapp se chay voi cau hinh:" -ForegroundColor Green
Write-Host "  Host : $appHost"
Write-Host "  Port : $appPort"
Write-Host "  Local: http://127.0.0.1:$appPort/"
if ($lanIp) {
    Write-Host "  LAN  : http://$lanIp`:$appPort/"
} else {
    Write-Host "  LAN  : Khong tu dong xac dinh duoc IP LAN. Hay dung ipconfig de kiem tra."
}
Write-Host ""
Write-Host "Nhan Ctrl+C de dung app." -ForegroundColor Yellow
Write-Host ""

$previousErrorActionPreference = $ErrorActionPreference
try {
    $ErrorActionPreference = "Continue"
    & $pythonExe -m uvicorn webapp.main:app --host $appHost --port $appPort 2>&1 |
        ForEach-Object {
            Write-Host $_
        }
} finally {
    $ErrorActionPreference = $previousErrorActionPreference
}

if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}
    }
