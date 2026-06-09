# LAN Deployment Guide

Huong dan nay dung cho van hanh LAN noi bo cua webapp TTVH.

## Nguyen tac

- Phai chay PowerShell Administrator khi mo firewall
- Neu `Get-NetTCPConnection` hien `127.0.0.1:8501` thi LAN chua truy cap duoc
- Can chay app voi `--host 0.0.0.0`
- Khong commit `.env`
- Khong dung SQL `sa` lau dai

## Chay app

```powershell
.\.venv\Scripts\python.exe -m uvicorn webapp.main:app --host 0.0.0.0 --port 8501
```

## Mo firewall

```powershell
New-NetFirewallRule -DisplayName "TTVH WebApp 8501" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8501
```

## Kiem tra port listen

```powershell
Get-NetTCPConnection -LocalPort 8501 -State Listen
```

## Kiem tra tu may khac

```powershell
Test-NetConnection 10.47.33.10 -Port 8501
```

## Ghi chu van hanh

- HTTP noi bo co the dung `APP_COOKIE_SECURE=false`
- Nen dung tai khoan SQL rieng cho app
- Nen lap lich rebuild warehouse va backup dinh ky
