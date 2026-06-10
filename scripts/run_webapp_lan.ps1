$ErrorActionPreference = "Stop"

function Get-LanIpv4Address {
    try {
        $candidates = Get-NetIPAddress -AddressFamily IPv4 -PrefixOrigin Dhcp,Manual -ErrorAction Stop |
            Where-Object {
                $_.IPAddress -notlike "127.*" -and
                $_.IPAddress -notlike "169.254.*"
            } |
            Sort-Object InterfaceMetric
        if ($candidates) {
            return $candidates[0].IPAddress
        }
    } catch {
        return $null
    }
    return $null
}

function Get-ListenProcessInfo {
    param([int]$Port)

    $connections = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    if (-not $connections) {
        return @()
    }

    $processIds = $connections | Select-Object -ExpandProperty OwningProcess -Unique
    $results = foreach ($processId in $processIds) {
        $proc = Get-Process -Id $processId -ErrorAction SilentlyContinue
        if ($proc) {
            [PSCustomObject]@{
                Id          = $proc.Id
                ProcessName = $proc.ProcessName
                LocalAddress = ($connections | Where-Object { $_.OwningProcess -eq $processId } | Select-Object -ExpandProperty LocalAddress -Unique) -join ", "
            }
        }
    }
    return @($results)
}

function Write-LogLine {
    param(
        [Parameter(Mandatory = $true)][string]$Message,
        [Parameter(Mandatory = $true)][string]$LogPath
    )
    $Message | Tee-Object -FilePath $LogPath -Append | ForEach-Object { Write-Host $_ }
}

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path -Parent $scriptDir
Set-Location $repoRoot

$logsDir = Join-Path $repoRoot "logs"
New-Item -ItemType Directory -Force -Path $logsDir | Out-Null
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$logPath = Join-Path $logsDir "webapp_lan_$timestamp.log"
$startedAt = Get-Date

$pythonExe = Join-Path $repoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $pythonExe)) {
    Write-LogLine -LogPath $logPath -Message "Status     : FAILED"
    Write-LogLine -LogPath $logPath -Message "Message    : Khong tim thay Python virtualenv tai .venv\\Scripts\\python.exe"
    exit 1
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
    Write-LogLine -LogPath $logPath -Message "Note       : APP_HOST trong .env la '$appHost', script ep ve 0.0.0.0 de mo LAN."
    $appHost = "0.0.0.0"
}

$lanIp = Get-LanIpv4Address
$listenInfo = Get-ListenProcessInfo -Port $appPort

Write-LogLine -LogPath $logPath -Message "StartedAt  : $($startedAt.ToString('o'))"
Write-LogLine -LogPath $logPath -Message "RepoRoot   : $repoRoot"
Write-LogLine -LogPath $logPath -Message "PythonExe  : $pythonExe"
Write-LogLine -LogPath $logPath -Message "Host       : $appHost"
Write-LogLine -LogPath $logPath -Message "Port       : $appPort"
Write-LogLine -LogPath $logPath -Message "LocalURL   : http://127.0.0.1:$appPort/"
if ($lanIp) {
    Write-LogLine -LogPath $logPath -Message "LanURL     : http://$lanIp`:$appPort/"
} else {
    Write-LogLine -LogPath $logPath -Message "LanURL     : Khong tu dong xac dinh duoc IP LAN."
}

if ($listenInfo.Count -gt 0) {
    foreach ($item in $listenInfo) {
        Write-LogLine -LogPath $logPath -Message "AlreadyListening: PID=$($item.Id) Process=$($item.ProcessName) Address=$($item.LocalAddress)"
    }
    Write-LogLine -LogPath $logPath -Message "ExitCode   : 0"
    Write-LogLine -LogPath $logPath -Message "FinishedAt : $((Get-Date).ToString('o'))"
    Write-LogLine -LogPath $logPath -Message "Duration   : $([Math]::Round(((Get-Date) - $startedAt).TotalSeconds, 2)) seconds"
    exit 0
}

Write-LogLine -LogPath $logPath -Message "ImportCheck: webapp.main"
$oldErrorActionPreference = $ErrorActionPreference
$uvicornExitCode = 0

try {
    $ErrorActionPreference = "Continue"
    & $pythonExe -c "import webapp.main; print('import ok')" 2>&1 |
        Tee-Object -FilePath $logPath -Append |
        ForEach-Object { Write-Host $_ }
    if ($LASTEXITCODE -ne 0) {
        Write-LogLine -LogPath $logPath -Message "Status     : FAILED"
        Write-LogLine -LogPath $logPath -Message "Message    : Import webapp.main that bai."
        exit 1
    }

    Write-LogLine -LogPath $logPath -Message "Status     : STARTING"
    Write-LogLine -LogPath $logPath -Message "Message    : Chay uvicorn foreground de Task Scheduler giu task Running."
    & $pythonExe -m uvicorn webapp.main:app --host $appHost --port $appPort 2>&1 |
        Tee-Object -FilePath $logPath -Append |
        ForEach-Object { Write-Host $_ }
    $uvicornExitCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $oldErrorActionPreference
    $finishedAt = Get-Date
    Write-LogLine -LogPath $logPath -Message "ExitCode   : $uvicornExitCode"
    Write-LogLine -LogPath $logPath -Message "FinishedAt : $($finishedAt.ToString('o'))"
    Write-LogLine -LogPath $logPath -Message "Duration   : $([Math]::Round(($finishedAt - $startedAt).TotalSeconds, 2)) seconds"
}

if ($uvicornExitCode -ne 0) {
    exit $uvicornExitCode
}
