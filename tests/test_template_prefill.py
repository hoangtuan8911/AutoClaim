import shutil
from pathlib import Path

import AutoClaim
import autoclaim_core as core
import ot_claim as ot

ROOT = Path(__file__).resolve().parent.parent


def test_no_personal_defaults_in_code():
    assert ot.DEFAULT_REQUEST_BY == ""
    assert ot.DEFAULT_POSITION == ""
    assert ot.DEFAULT_DEPARTMENT == ""
    assert ot.DEFAULT_MANAGER == ""
    for name in ("AutoClaim.pyw", "autoclaim_core.py", "ot_claim.py"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert "Lại Hoàng Tuấn" not in text
        assert "Peter Lam" not in text


def test_claim_template_fields_are_read(tmp_path):
    path = tmp_path / "mine.xlsx"
    shutil.copy(ROOT / "Template_Claim.xlsx", path)
    core.apply_personal_fields(path, "Nguyễn Văn A (Nguyen Van A)", "12345", "0011", "VCB", "Thủ Đức")
    assert core.template_personal_fields(path) == {
        "STAFF_NAME_VI": "Nguyễn Văn A", "STAFF_NAME_EN": "Nguyen Van A", "EMP_CODE": "12345",
        "ACCOUNT": "0011", "BANK": "VCB", "BRANCH": "Thủ Đức",
    }


def test_ot_template_fields_are_read():
    fields = ot.template_fields(ROOT / "OT Form.docx")
    assert set(fields) == {"OT_REQUEST_BY", "OT_POSITION", "OT_DEPARTMENT", "OT_MANAGER"}
    assert all(fields.values())


def test_choosing_templates_fills_settings(tmp_path, monkeypatch):
    path = tmp_path / "mine.xlsx"
    shutil.copy(ROOT / "Template_Claim.xlsx", path)
    core.apply_personal_fields(path, "Trần B (Tran B)", "777", "999", "ACB", "Q1")
    app = AutoClaim.AutoClaimApp()
    app.withdraw()
    for var in (app.staff_vi_var, app.ot_by_var, app.ot_manager_var):
        var.set("")
    picks = iter([str(path), str(ROOT / "OT Form.docx")])
    monkeypatch.setattr(AutoClaim.filedialog, "askopenfilename", lambda **_k: next(picks))
    app.browse_template()
    assert app.staff_vi_var.get() == "Trần B"
    assert app.staff_en_var.get() == "Tran B"
    assert app.emp_code_var.get() == "777"
    assert app.branch_var.get() == "Q1"
    app.browse_ot_template()
    expected = ot.template_fields(ROOT / "OT Form.docx")
    assert app.ot_by_var.get() == expected["OT_REQUEST_BY"]
    assert app.ot_manager_var.get() == expected["OT_MANAGER"]
    app.destroy()
