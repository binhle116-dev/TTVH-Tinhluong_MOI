import json

from webapp.repositories import attendance_530100_repository as repo


def test_load_attendance_530100_payload_migrates_legacy(monkeypatch, tmp_path):
    stable_dir = tmp_path / "data" / "app_data" / "attendance_530100"
    legacy_dir = tmp_path / "temp" / "attendance_530100"
    legacy_dir.mkdir(parents=True, exist_ok=True)
    (legacy_dir / "attendance_530100.json").write_text(
        json.dumps(
            {
                "office_code": "530100",
                "rows": [
                    {"date": "2026-06-01", "employee_key": "HRM::00000001"},
                    {"date": "2026-07-01", "employee_key": "HRM::00000002"},
                ],
                "updated_at": "2026-06-09T01:00:00+00:00",
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    monkeypatch.setattr(repo, "attendance_530100_storage_dir", lambda: stable_dir)
    monkeypatch.setattr(repo, "attendance_530100_storage_path", lambda: stable_dir / "attendance_530100.json")
    monkeypatch.setattr(repo, "attendance_530100_backup_dir", lambda: stable_dir / "backups")
    monkeypatch.setattr(repo, "attendance_530100_legacy_storage_path", lambda: legacy_dir / "attendance_530100.json")

    payload = repo.load_attendance_530100_payload()

    assert payload["migrated_from_legacy"] is True
    assert set(payload["months"]) == {"2026-06", "2026-07"}
    assert (stable_dir / "attendance_530100.json").exists()


def test_save_attendance_530100_payload_creates_backup_and_prunes(monkeypatch, tmp_path):
    stable_dir = tmp_path / "data" / "app_data" / "attendance_530100"
    backup_dir = stable_dir / "backups"
    stable_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(repo, "attendance_530100_storage_dir", lambda: stable_dir)
    monkeypatch.setattr(repo, "attendance_530100_storage_path", lambda: stable_dir / "attendance_530100.json")
    monkeypatch.setattr(repo, "attendance_530100_backup_dir", lambda: backup_dir)
    monkeypatch.setattr(repo, "attendance_530100_legacy_storage_path", lambda: tmp_path / "legacy.json")

    repo.save_attendance_530100_payload({"office_code": "530100", "months": {"2026-06": {"month": "2026-06", "rows": []}}}, backup=False)
    for index in range(35):
        repo.save_attendance_530100_payload(
            {"office_code": "530100", "months": {"2026-06": {"month": "2026-06", "rows": [{"seq": index}]}}},
            backup=True,
        )

    backups = sorted(backup_dir.glob("attendance_530100_*.json"))
    assert len(backups) <= repo.MAX_ATTENDANCE_530100_BACKUPS
    assert (stable_dir / "attendance_530100.json").exists()


def test_backup_paths_do_not_overwrite_with_fast_consecutive_saves(monkeypatch, tmp_path):
    stable_dir = tmp_path / "data" / "app_data" / "attendance_530100"
    backup_dir = stable_dir / "backups"
    stable_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(repo, "attendance_530100_storage_dir", lambda: stable_dir)
    monkeypatch.setattr(repo, "attendance_530100_storage_path", lambda: stable_dir / "attendance_530100.json")
    monkeypatch.setattr(repo, "attendance_530100_backup_dir", lambda: backup_dir)
    monkeypatch.setattr(repo, "attendance_530100_legacy_storage_path", lambda: tmp_path / "legacy.json")

    repo.save_attendance_530100_payload({"office_code": "530100", "months": {"2026-06": {"month": "2026-06", "rows": [{"seq": 0}]}}}, backup=False)
    first = repo.backup_attendance_530100_payload_if_exists()
    second = repo.backup_attendance_530100_payload_if_exists()

    assert first is not None
    assert second is not None
    assert first != second
    assert first.exists()
    assert second.exists()
