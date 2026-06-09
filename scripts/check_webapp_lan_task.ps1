$ErrorActionPreference = "Stop"

$taskName = "TTVH WebApp LAN"
$task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
$taskInfo = $null

if (-not $task) {
    Write-Host "Task '$taskName': KHONG TON TAI" -ForegroundColor Yellow
} else {
    $taskInfo = Get-ScheduledTaskInfo -TaskName $taskName
    Write-Host "Task '$taskName': TON TAI" -ForegroundColor Green
    Write-Host "State         : $($task.State)"
    Write-Host "LastRunTime   : $($taskInfo.LastRunTime)"
    Write-Host "LastTaskResult: $($taskInfo.LastTaskResult)"
}

Write-Host ""
$connections = Get-NetTCPConnection -LocalPort 8501 -State Listen -ErrorAction SilentlyContinue
if (-not $connections) {
    Write-Host "Port 8501: chua listen" -ForegroundColor Yellow
} else {
    $listenAddresses = $connections |
        Select-Object -ExpandProperty LocalAddress -Unique
    Write-Host "Port 8501: dang listen" -ForegroundColor Green
    Write-Host "Dia chi nghe: $($listenAddresses -join ', ')"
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
Write-Host "Local URL: http://127.0.0.1:8501/"
if ($lanIp) {
    Write-Host "LAN URL  : http://$lanIp`:8501/"
} else {
    Write-Host "LAN URL  : Khong tu dong xac dinh duoc IP LAN."
}
