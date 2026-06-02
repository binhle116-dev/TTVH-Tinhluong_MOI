from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

try:
    import paramiko
except ImportError:  # pragma: no cover - fallback for locked-down runtime
    paramiko = None


HOST = "10.1.45.10"
PORT = 22
USERNAME = "cas_hue"
PASSWORD = "ccrqM3fcgj"
REMOTE_DIR = "SLP Chitiet"
ROOT_DIR = Path(__file__).resolve().parents[1]
LOCAL_DIR = ROOT_DIR / "database" / "delivery_slp_sync"
FILE_PATTERN = re.compile(r"^SanLuongChiTiet_(\d{2})(\d{2})(\d{4})(?:[_-]?001)?\.xlsx$", re.IGNORECASE)
SINCE_DATE = date(2026, 4, 1)
WINSCP_PATH = Path(r"C:\Program Files (x86)\WinSCP\WinSCP.com")
TMP_DIR = ROOT_DIR / "database" / "_tmp" / "winscp-sync"


@dataclass
class SyncStats:
    scanned: int = 0
    matched: int = 0
    downloaded: int = 0
    skipped: int = 0


def parse_file_date(name: str) -> date | None:
    matched = FILE_PATTERN.match(name)
    if not matched:
        return None
    day_value = int(matched.group(1))
    month_value = int(matched.group(2))
    year_value = int(matched.group(3))
    try:
        return date(year_value, month_value, day_value)
    except ValueError:
        return None


def should_download(local_path: Path, remote_size: int, remote_mtime: int) -> bool:
    if not local_path.exists():
        return True
    local_stat = local_path.stat()
    if local_stat.st_size != remote_size:
        return True
    local_mtime = int(local_stat.st_mtime)
    return remote_mtime > local_mtime


def sync_files() -> SyncStats:
    if paramiko is None:
        return sync_files_winscp()
    LOCAL_DIR.mkdir(parents=True, exist_ok=True)
    stats = SyncStats()
    transport = paramiko.Transport((HOST, PORT))
    try:
        transport.connect(username=USERNAME, password=PASSWORD)
        sftp = paramiko.SFTPClient.from_transport(transport)
        try:
            for entry in sftp.listdir_attr(REMOTE_DIR):
                stats.scanned += 1
                name = entry.filename
                file_date = parse_file_date(name)
                if file_date is None or file_date < SINCE_DATE:
                    continue
                stats.matched += 1
                local_path = LOCAL_DIR / name
                if should_download(local_path, entry.st_size, entry.st_mtime):
                    remote_path = f"{REMOTE_DIR}/{name}"
                    sftp.get(remote_path, str(local_path))
                    timestamp = datetime.fromtimestamp(entry.st_mtime).timestamp()
                    local_path.touch()
                    local_path.chmod(0o666)
                    # Best effort: align mtime with remote source.
                    import os

                    os.utime(local_path, (timestamp, timestamp))
                    stats.downloaded += 1
                else:
                    stats.skipped += 1
        finally:
            sftp.close()
    finally:
        transport.close()
    return stats


def sync_files_winscp() -> SyncStats:
    if not WINSCP_PATH.exists():
        raise RuntimeError("Khong tim thay paramiko va WinSCP.com de dong bo SFTP.")

    LOCAL_DIR.mkdir(parents=True, exist_ok=True)
    stats = SyncStats()
    session_url = f"sftp://{USERNAME}:{PASSWORD}@{HOST}:{PORT}/"
    script_lines = [
        "option batch abort",
        "option confirm off",
        f'open "{session_url}"',
        f'ls "{REMOTE_DIR}"',
        "exit",
    ]

    TMP_DIR.mkdir(parents=True, exist_ok=True)
    script_path = TMP_DIR / "list.txt"
    download_path = TMP_DIR / "download.txt"
    try:
        script_path.write_text("\n".join(script_lines), encoding="utf-8")
        result = subprocess.run(
            [str(WINSCP_PATH), f"/script={script_path}"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip() or result.stdout.strip() or "WinSCP ls bi loi.")

        download_script = [
            "option batch abort",
            "option confirm off",
            f'open "{session_url}"',
        ]
        for line in result.stdout.splitlines():
            parts = line.split()
            if len(parts) < 9:
                continue
            name = parts[-1].strip()
            file_date = parse_file_date(name)
            if file_date is None or file_date < SINCE_DATE:
                continue
            stats.scanned += 1
            stats.matched += 1
            remote_size = 0
            try:
                remote_size = int(parts[4])
            except ValueError:
                remote_size = 0
            remote_mtime = 0
            local_path = LOCAL_DIR / name
            if should_download(local_path, remote_size, remote_mtime):
                download_script.append(f'get "{REMOTE_DIR}/{name}" "{local_path}"')
                stats.downloaded += 1
            else:
                stats.skipped += 1
        download_script.append("exit")

        if stats.downloaded:
            download_path.write_text("\n".join(download_script), encoding="utf-8")
            result = subprocess.run(
                [str(WINSCP_PATH), f"/script={download_path}"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="ignore",
            )
            if result.returncode != 0:
                raise RuntimeError(result.stderr.strip() or result.stdout.strip() or "WinSCP get bi loi.")
    finally:
        for path in (script_path, download_path):
            if path.exists():
                path.unlink()
    return stats


def main() -> int:
    stats = sync_files()
    print(
        f"SFTP sync xong: scanned={stats.scanned}, matched={stats.matched}, "
        f"downloaded={stats.downloaded}, skipped={stats.skipped}, local='{LOCAL_DIR}'"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
