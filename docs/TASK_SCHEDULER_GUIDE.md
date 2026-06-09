# Huong dan Task Scheduler cho webapp LAN

## 1. Muc tieu

Tu dong chay webapp LAN sau khi dang nhap Windows bang Scheduled Task, khong can mo terminal thu cong.

Ten task mac dinh:

- `TTVH WebApp LAN`

## 2. Dang ky task

```powershell
.\scripts\register_webapp_lan_task.ps1
```

Neu task da ton tai va muon ghi de:

```powershell
.\scripts\register_webapp_lan_task.ps1 -Force
```

Task se:

- chay `powershell.exe`
- goi `scripts\run_webapp_lan.ps1`
- dung working directory la root repo
- trigger tai thoi diem dang nhap Windows

## 3. Kiem tra task

```powershell
.\scripts\check_webapp_lan_task.ps1
```

Script kiem tra:

- task co ton tai khong
- `State`
- `LastRunTime`
- `LastTaskResult`
- port `8501` co listen khong
- goi y Local URL va LAN URL

## 4. Go task

```powershell
.\scripts\unregister_webapp_lan_task.ps1
```

Hoac:

```powershell
.\scripts\unregister_webapp_lan_task.ps1 -Force
```

## 5. Loi thuong gap

### 5.1 Sai quyen

- Task dang ky thanh cong nhung khong chay dung ngu can thiet
- Can dang nhap dung tai khoan van hanh

### 5.2 Execution Policy

- PowerShell chan script neu goi truc tiep
- Script da dung `-ExecutionPolicy Bypass` trong action de giam van de nay

### 5.3 Port bi chiem

- Process khac dang listen `8501`
- Dung:

```powershell
Get-NetTCPConnection -LocalPort 8501 -State Listen
```

### 5.4 Working directory sai

- Neu task chay sai thu muc, app co the khong tim thay `.venv` hoac module repo
- Script dang ky task da set working directory ve root repo

### 5.5 App bind sai host

- Neu app bind `127.0.0.1` thi may khac trong LAN khong vao duoc
- Script runtime ep host `0.0.0.0`

## 6. Luu y an toan

- Khong commit `.env`
- Khong luu mat khau trong script
- Khong dung SQL `sa` lau dai neu co the tach tai khoan rieng cho app
