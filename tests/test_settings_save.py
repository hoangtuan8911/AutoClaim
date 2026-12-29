import hashlib
import shutil
from pathlib import Path

import AutoClaim
import autoclaim_core as core
import ot_claim as ot

ROOT = Path(__file__).resolve().parent.parent


def _digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _app(tmp_path, monkeypatch):
    shutil.copy(ROOT / "Template_Claim.xlsx", tmp_path / "Template_Claim.xlsx")
    shutil.copy(ROOT / "OT Form.docx", tmp_path / "OT Form.docx")
    original = core.app_paths

    def paths(app_dir):
        result = original(app_dir)
        result.update(
            template=tmp_path / "Template_Claim.xlsx", ot_template=tmp_path / "OT Form.docx",
            settings=tmp_path / "settings.dat", tracking=tmp_path / "tracking.json",
            claim_history=tmp_path / "claim_history.json", ot_history=tmp_path / "ot_history.json",
        )
        return result

    monkeypatch.setattr(core, "app_paths", paths)
    app = AutoClaim.AutoClaimApp()
    app.withdraw()
    return app


def _fill(app, tmp_path):
    (tmp_path / "csa").mkdir(exist_ok=True)
    app.location_var.set("HCM")
    app.source_var.set(str(tmp_path / "csa"))
    app.output_var.set(str(tmp_path / "out"))
    app.staff_vi_var.set("Nguyễn Văn A")
    app.staff_en_var.set("Nguyen Van A")
    app.emp_code_var.set("12345")
    app.account_var.set("0011")
    app.bank_var.set("VCB")
    app.branch_var.set("Thủ Đức")
    app.ot_by_var.set("Nguyễn Văn A")
    app.ot_position_var.set("Kỹ sư")
    app.ot_department_var.set("Service")
    app.ot_manager_var.set("Trần B")


def test_bundled_forms_are_blank():
    assert set(core.template_personal_fields(ROOT / "Template_Claim.xlsx").values()) == {""}
    assert set(ot.template_fields(ROOT / "OT Form.docx").values()) == {""}
    for name in ("Template_Claim.xlsx", "OT Form.docx"):
        import zipfile
        meta = zipfile.ZipFile(ROOT / name).read("docProps/core.xml").decode("utf-8")
        assert "Nick" not in meta


def test_apply_ot_fields_keeps_the_form_valid(tmp_path):
    path = tmp_path / "ot.docx"
    shutil.copy(ROOT / "OT Form.docx", path)
    fields = {"OT_REQUEST_BY": "A & B", "OT_POSITION": "Kỹ sư", "OT_DEPARTMENT": "Service", "OT_MANAGER": "Trần B"}
    ot.apply_template_fields(path, fields)
    assert ot.template_fields(path) == fields
    assert ot.template_issue(path) == ""
    ot.apply_template_fields(path, dict(fields, OT_MANAGER="Lê C"))
    assert ot.template_fields(path)["OT_MANAGER"] == "Lê C"


def test_save_writes_both_forms_with_processing_and_notice(tmp_path, monkeypatch):
    app = _app(tmp_path, monkeypatch)
    app.open_settings()
    _fill(app, tmp_path)
    busy, notices = [], []
    real_wait = app._set_wait_cursor
    monkeypatch.setattr(app, "_set_wait_cursor", lambda flag: (busy.append(flag), real_wait(flag)))
    monkeypatch.setattr(app, "popup", lambda title, body, confirm=False: notices.append((title, body)))
    app._commit_settings()
    assert busy[:2] == [True, False]
    assert notices and "template" in notices[-1][1]
    assert core.template_personal_fields(tmp_path / "Template_Claim.xlsx")["STAFF_NAME_EN"] == "Nguyen Van A"
    assert ot.template_fields(tmp_path / "OT Form.docx")["OT_MANAGER"] == "Trần B"
    assert app.settings["SETUP_DONE"] == "1"
    app.destroy()


def test_old_file_only_gives_details(tmp_path, monkeypatch):
    old_claim = tmp_path / "old.xlsx"
    shutil.copy(ROOT / "Template_Claim.xlsx", old_claim)
    core.apply_personal_fields(old_claim, "Trần B (Tran B)", "777", "999", "ACB", "Q1")
    app = _app(tmp_path, monkeypatch)
    before = (_digest(tmp_path / "Template_Claim.xlsx"), _digest(tmp_path / "OT Form.docx"))
    monkeypatch.setattr(AutoClaim.filedialog, "askopenfilename", lambda **_k: str(old_claim))
    app.browse_template()
    assert app.staff_vi_var.get() == "Trần B"
    assert (_digest(tmp_path / "Template_Claim.xlsx"), _digest(tmp_path / "OT Form.docx")) == before
    app.destroy()


def test_leaving_unsaved_asks_and_restores(tmp_path, monkeypatch):
    app = _app(tmp_path, monkeypatch)
    app.open_settings()
    popup = app._settings_popup
    hidden = []
    monkeypatch.setattr(app, "_hide_popup", lambda p: hidden.append(p))
    app.bank_var.set("Ngân hàng mới")
    asked = []
    monkeypatch.setattr(app, "ask_yes_no", lambda *a, **k: (asked.append(a), False)[1])
    app._close_settings(popup)
    assert asked and "chưa lưu" in asked[0][1].lower()
    assert app.bank_var.get() == "Ngân hàng mới"
    assert hidden == []
    monkeypatch.setattr(app, "ask_yes_no", lambda *a, **k: True)
    app._close_settings(popup)
    assert app.bank_var.get() == ""
    assert hidden == [popup]
    app.destroy()


def test_leaving_without_changes_does_not_ask(tmp_path, monkeypatch):
    app = _app(tmp_path, monkeypatch)
    app.open_settings()
    hidden = []
    monkeypatch.setattr(app, "_hide_popup", lambda p: hidden.append(p))
    monkeypatch.setattr(app, "ask_yes_no", lambda *a, **k: (_ for _ in ()).throw(AssertionError("asked")))
    app._close_settings(app._settings_popup)
    assert hidden == [app._settings_popup]
    app.destroy()
