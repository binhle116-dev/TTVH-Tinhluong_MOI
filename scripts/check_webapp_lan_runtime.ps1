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

function Get-ListenInfo {
    param([int]$Port)

    $connections = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    $results = @()

    if ($connections) {
        $results = foreach ($processId in ($connections | Select-Object -ExpandProperty OwningProcess -Unique)) {
            $proc = Get-Process -Id $processId -ErrorAction SilentlyContinue
            if ($proc) {
                [PSCustomObject]@{
                    Id = $proc.Id
                    ProcessName = $proc.ProcessName
                    LocalAddress = ($connections | Where-Object { $_.OwningProcess -eq $processId } | Select-Object -ExpandProperty LocalAddress -Unique) -join ", "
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
                LocalAddress = $localAddress
            }
        }
    }
    return @($fallbackResults)
}

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path -Parent $scriptDir
Set-Location $repoRoot

$port = 8501
$taskName = "TTVH WebApp LAN"
$lanIp = Get-LanIpv4Address
$listenInfo = Get-ListenInfo -Port $port
$listenCount = @($listenInfo).Count
$localUrl = "http://127.0.0.1:$port/"
$lanUrl = if ($lanIp) { "http://$lanIp`:$port/" } else { $null }
$localHttpStatus = "UNKNOWN"
$runtimeStatus = "STOPPED"
$runtimeMessage = $null

Write-Host "RepoRoot          : $repoRoot"
Write-Host "Port              : $port"
Write-Host "LocalURL          : $localUrl"
Write-Host "LanURL            : $(if ($lanUrl) { $lanUrl } else { 'Khong tu dong xac dinh duoc IP LAN.' })"

if ($listenCount -gt 0) {
    foreach ($item in $listenInfo) {
        $runtimeStatus = "RUNNING"
        $runtimeMessage = "PID=$($item.Id) Process=$($item.ProcessName) Address=$($item.LocalAddress)"
        break
    }
}

try {
    $response = Invoke-WebRequest -Uri $localUrl -UseBasicParsing -Method Get -TimeoutSec 5
    $localHttpStatus = [string]$response.StatusCode
} catch {
    $message = $_.Exception.Message
    if ($message -match "Unable to connect" -or $message -match "actively refused") {
        $localHttpStatus = "CONNECTION_REFUSED"
    } else {
        $localHttpStatus = "ERROR - $message"
    }
}
if ($listenCount -eq 0) {
    if ($localHttpStatus -match "^\d{3}$") {
        $runtimeStatus = "RUNNING_HTTP_ONLY"
        $runtimeMessage = "Khong doc duoc socket listener, nhung local HTTP dang phan hoi."
    }
}
Write-Host "ListenStatus      : $runtimeStatus"
if ($runtimeMessage) {
    Write-Host "Listener          : $runtimeMessage"
}
Write-Host "LocalHttpStatus   : $localHttpStatus"

$task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if (-not $task) {
    Write-Host "TaskStatus        : NOT_FOUND"
} else {
    $taskInfo = Get-ScheduledTaskInfo -TaskName $taskName
    Write-Host "TaskStatus        : FOUND"
    Write-Host "TaskState         : $($task.State)"
    Write-Host "LastRunTime       : $($taskInfo.LastRunTime)"
    Write-Host "LastTaskResult    : $($taskInfo.LastTaskResult)"
    Write-Host "NextRunTime       : $($taskInfo.NextRunTime)"
}

$latestLog = Get-ChildItem -Path (Join-Path $repoRoot "logs") -Filter "webapp_lan_*.log" -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1
if ($latestLog) {
    Write-Host "LatestLog         : $($latestLog.FullName)"
} else {
    Write-Host "LatestLog         : -"
}

if ($listenCount -eq 0 -and $localHttpStatus -notmatch "^\d{3}$") {
    Write-Host ""
    Write-Host "Goi y khac phuc:" -ForegroundColor Yellow
    Write-Host "  1. Chay .\\scripts\\ensure_webapp_lan_running.ps1"
    Write-Host "  2. Kiem tra Task Scheduler bang .\\scripts\\check_webapp_lan_task.ps1"
    Write-Host "  3. Kiem tra firewall va host 0.0.0.0"
}
