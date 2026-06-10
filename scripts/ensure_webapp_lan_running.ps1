$ErrorActionPreference = "Stop"

function Write-LogLine {
    param(
        [Parameter(Mandatory = $true)][string]$Message,
        [Parameter(Mandatory = $true)][string]$LogPath
    )
    $Message | Tee-Object -FilePath $LogPath -Append | ForEach-Object { Write-Host $_ }
}

function Get-ListenInfo {
    param([int]$Port)

    $connections = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    $results = @()

    if ($connections) {
        $pids = $connections | Select-Object -ExpandProperty OwningProcess -Unique
        $results = foreach ($processId in $pids) {
            $proc = Get-Process -Id $processId -ErrorAction SilentlyContinue
            if ($proc) {
                [PSCustomObject]@{
                    Id = $proc.Id
                    ProcessName = $proc.ProcessName
                    Address = ($connections | Where-Object { $_.OwningProcess -eq $processId } | Select-Object -ExpandProperty LocalAddress -Unique) -join ", "
                }
            }
        }
    }

    if (@($results).Count -gt 0) {
        return @($results)
    }

    $netstatLines = netstat -ano -p tcp 2>$null | Select-String -Pattern "LISTENING\s+(\d+)$"
    if (-not $netstatLines) {
        return @()
    }
    $fallbackResults = foreach ($line in $netstatLines) {
        $parts = ($line.ToString() -replace "\s+", " ").Trim().Split(" ")
        if ($parts.Count -lt 5) {
            continue
        }
        $localEndpoint = $parts[1]
        $state = $parts[3]
        $owningProcess = $parts[4]
        if ($state -ne "LISTENING" -or $localEndpoint -notmatch ":(\d+)$") {
            continue
        }
        $localPort = [int]$Matches[1]
        if ($localPort -ne $Port) {
            continue
        }
        $proc = Get-Process -Id ([int]$owningProcess) -ErrorAction SilentlyContinue
        if ($proc) {
            $localAddress = $localEndpoint.Substring(0, $localEndpoint.LastIndexOf(":"))
            [PSCustomObject]@{
                Id = $proc.Id
                ProcessName = $proc.ProcessName
                Address = $localAddress
            }
        }
    }
    return @($fallbackResults)
}

function Test-LocalHttp {
    param([int]$Port)

    try {
        $response = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/" -UseBasicParsing -Method Get -TimeoutSec 5
        return [PSCustomObject]@{
            Reachable = $true
            StatusCode = [string]$response.StatusCode
        }
    } catch {
        $message = $_.Exception.Message
        if ($message -match "Unable to connect" -or $message -match "actively refused") {
            return [PSCustomObject]@{
                Reachable = $false
                StatusCode = "CONNECTION_REFUSED"
            }
        }
        return [PSCustomObject]@{
            Reachable = $false
            StatusCode = "ERROR"
        }
    }
}

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path -Parent $scriptDir
Set-Location $repoRoot

$logsDir = Join-Path $repoRoot "logs"
New-Item -ItemType Directory -Force -Path $logsDir | Out-Null
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$logPath = Join-Path $logsDir "webapp_lan_watchdog_$timestamp.log"
$taskName = "TTVH WebApp LAN"
$port = 8501
$runScript = Join-Path $scriptDir "run_webapp_lan.ps1"

Write-LogLine -LogPath $logPath -Message "StartedAt  : $((Get-Date).ToString('o'))"
Write-LogLine -LogPath $logPath -Message "RepoRoot   : $repoRoot"
Write-LogLine -LogPath $logPath -Message "Port       : $port"

$listenInfo = Get-ListenInfo -Port $port
if (@($listenInfo).Count -gt 0) {
    foreach ($item in $listenInfo) {
        Write-LogLine -LogPath $logPath -Message "Status     : RUNNING"
        Write-LogLine -LogPath $logPath -Message "Listener   : PID=$($item.Id) Process=$($item.ProcessName) Address=$($item.Address)"
    }
    exit 0
}

$localHttp = Test-LocalHttp -Port $port
if ($localHttp.Reachable) {
    Write-LogLine -LogPath $logPath -Message "Status     : RUNNING_HTTP_ONLY"
    Write-LogLine -LogPath $logPath -Message "HttpStatus : $($localHttp.StatusCode)"
    Write-LogLine -LogPath $logPath -Message "Message    : Khong doc duoc listener, nhung local HTTP dang phan hoi."
    exit 0
}

Write-LogLine -LogPath $logPath -Message "Status     : NOT_LISTENING"
Write-LogLine -LogPath $logPath -Message "Action     : Bat dau thu khoi dong lai webapp."

$started = $false
$task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if ($task) {
    try {
        Start-ScheduledTask -TaskName $taskName
        Write-LogLine -LogPath $logPath -Message "Action     : Da goi Start-ScheduledTask '$taskName'."
        $started = $true
    } catch {
        Write-LogLine -LogPath $logPath -Message "Warning    : Start-ScheduledTask that bai: $($_.Exception.Message)"
    }
} else {
    Write-LogLine -LogPath $logPath -Message "Warning    : Khong tim thay Scheduled Task '$taskName'."
}

if (-not $started) {
    if (-not (Test-Path $runScript)) {
        Write-LogLine -LogPath $logPath -Message "Status     : FAILED"
        Write-LogLine -LogPath $logPath -Message "Message    : Khong tim thay script run_webapp_lan.ps1."
        exit 1
    }

    try {
        $process = Start-Process -FilePath "powershell.exe" `
            -ArgumentList @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", $runScript) `
            -WorkingDirectory $repoRoot `
            -WindowStyle Hidden `
            -PassThru
        Write-LogLine -LogPath $logPath -Message "Action     : Fallback Start-Process powershell.exe PID=$($process.Id)."
        $started = $true
    } catch {
        Write-LogLine -LogPath $logPath -Message "Status     : FAILED"
        Write-LogLine -LogPath $logPath -Message "Message    : Fallback Start-Process that bai: $($_.Exception.Message)"
        exit 1
    }
}

Start-Sleep -Seconds 12
$listenAfter = Get-ListenInfo -Port $port
if (@($listenAfter).Count -gt 0) {
    foreach ($item in $listenAfter) {
        Write-LogLine -LogPath $logPath -Message "Status     : RUNNING"
        Write-LogLine -LogPath $logPath -Message "Listener   : PID=$($item.Id) Process=$($item.ProcessName) Address=$($item.Address)"
    }
    exit 0
}

$localHttpAfter = Test-LocalHttp -Port $port
if ($localHttpAfter.Reachable) {
    Write-LogLine -LogPath $logPath -Message "Status     : RUNNING_HTTP_ONLY"
    Write-LogLine -LogPath $logPath -Message "HttpStatus : $($localHttpAfter.StatusCode)"
    Write-LogLine -LogPath $logPath -Message "Message    : Port listener khong doc duoc on dinh, nhung HTTP local da phan hoi sau khi start."
    exit 0
}

Write-LogLine -LogPath $logPath -Message "Status     : FAILED"
Write-LogLine -LogPath $logPath -Message "HttpStatus : $($localHttpAfter.StatusCode)"
Write-LogLine -LogPath $logPath -Message "Message    : Sau khi start lai 12 giay, port 8501 van chua listen va local HTTP chua phan hoi."
exit 1
