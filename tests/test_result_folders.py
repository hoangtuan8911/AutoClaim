from datetime import datetime

import autoclaim_core as core


def _make(root, tag, folder, filename):
    target = root / tag / folder
    target.mkdir(parents=True, exist_ok=True)
    (target / filename).write_bytes(b"x")
    return target


def test_last_claim_date_reads_folders_made_by_the_web_app(tmp_path):
    # Bản .pyw tạo 20261217, bản web tạo 20261228 với tên file có ngày.
    _make(tmp_path, "HCM", "20261217", "Claim_Summary_HCM.xlsx")
    _make(tmp_path, "HCM", "20261228", "Claim_Summary_HCM_2026Dec28.xlsx")
    assert core.last_claim_date(tmp_path, "HCM") == datetime(2026, 12, 28)
    assert core.newer_result_folders(tmp_path, "HCM", core.last_claim_date(tmp_path, "HCM")) == []


def test_last_claim_date_keeps_tags_apart(tmp_path):
    _make(tmp_path, "TINH", "20261228", "Claim_Summary_TINH_2026Dec28.xlsx")
    _make(tmp_path, "HCM", "20261210", "Claim_Summary_HCM.xlsx")
    assert core.last_claim_date(tmp_path, "HCM") == datetime(2026, 12, 10)
    assert core.last_claim_date(tmp_path, "TINH") == datetime(2026, 12, 28)


def test_backup_names_match_the_web_app():
    assert core.backup_folder_name("20261228", "202612281015", []) == "20261228_backup202612281015"
    used = ["20261228_backup202612281015", "20261228_backup202612281015_2"]
    assert core.backup_folder_name("20261228", "202612281015", used) == "20261228_backup202612281015_3"


def test_newer_folders_are_renamed_not_deleted(tmp_path):
    old = _make(tmp_path, "HCM", "20261228", "Claim_Summary_HCM_2026Dec28.xlsx")
    names = core.backup_result_folders(tmp_path, "HCM", ["20261228"], now=datetime(2026, 12, 28, 10, 15))
    assert names == ["20261228_backup202612281015"]
    assert not old.exists()
    assert (tmp_path / "HCM" / names[0] / "Claim_Summary_HCM_2026Dec28.xlsx").exists()
    assert core.last_claim_date(tmp_path, "HCM") is None


def test_export_again_today_keeps_a_backup(tmp_path):
    template = core.Path(__file__).resolve().parent.parent / "Template_Claim.xlsx"
    today = datetime.now().strftime("%Y%m%d")
    old = _make(tmp_path, "TINH", today, "Claim_Summary_TINH.xlsx")
    (old / "ghi_chu.txt").write_text("cũ", encoding="utf-8")
    rows = [{"manual": True, "tag": "TINH", "date": "05/12/2026", "description": "Khach san",
             "invoice": "1", "amounts": {6: 500000}}]
    results, logs = core.export_groups(template, tmp_path, {"TINH": {"rows": rows, "is_tinh": True}}, 160000)
    assert results and (tmp_path / "TINH" / today / "Claim_Summary_TINH.xlsx").exists()
    backups = [child for child in (tmp_path / "TINH").iterdir() if "_backup" in child.name]
    assert len(backups) == 1
    assert (backups[0] / "ghi_chu.txt").read_text(encoding="utf-8") == "cũ"
    assert any("backup" in line for line in logs)
