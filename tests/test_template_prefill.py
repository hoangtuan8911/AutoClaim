import re
import shutil
import zipfile
from pathlib import Path

import AutoClaim
import autoclaim_core as core
import ot_claim as ot

ROOT = Path(__file__).resolve().parent.parent


OT_VALUES = {
    "request by": "Nguyễn Văn A",
    "position": "Kỹ sư",
    "department": "Service",
    "request to (line manager)": "Trần B",
}


def _filled_ot_form(dest):
    """Bản sao OT Form.docx có điền 4 ô thông tin người, để thử tự điền."""
    def text(xml):
        return " ".join("".join(re.findall(r"<w:t(?:\s[^>]*)?>([^<]*)</w:t>", xml)).split()).lower()

    def fill(match):
        row = match.group(0)
        cells = list(re.finditer(r"<w:tc[ >].*?</w:tc>", row, flags=re.S))
        if len(cells) < 2 or text(cells[0].group(0)) not in OT_VALUES:
            return row
        last = cells[-1]
        value = OT_VALUES[text(cells[0].group(0))]
        filled = re.sub(r"(<w:t(?:\s[^>]*)?>)(</w:t>)", lambda m: m.group(1) + value + m.group(2), last.group(0), count=1)
        return row[:last.start()] + filled + row[last.end():]

    with zipfile.ZipFile(ROOT / "OT Form.docx") as zin, zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == "word/document.xml":
                data = re.sub(r"<w:tr[ >].*?</w:tr>", fill, data.decode("utf-8"), flags=re.S).encode("utf-8")
            zout.writestr(info, data)
    return dest


def test_bundled_ot_form_has_no_personal_details():
    assert ot.template_issue(ROOT / "OT Form.docx") == ""
    assert set(ot.template_fields(ROOT / "OT Form.docx").values()) == {""}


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


def test_ot_template_fields_are_read(tmp_path):
    fields = ot.template_fields(_filled_ot_form(tmp_path / "ot.docx"))
    assert fields == {
        "OT_REQUEST_BY": "Nguyễn Văn A", "OT_POSITION": "Kỹ sư",
        "OT_DEPARTMENT": "Service", "OT_MANAGER": "Trần B",
    }


def test_choosing_templates_fills_settings(tmp_path, monkeypatch):
    path = tmp_path / "mine.xlsx"
    shutil.copy(ROOT / "Template_Claim.xlsx", path)
    core.apply_personal_fields(path, "Trần B (Tran B)", "777", "999", "ACB", "Q1")
    app = AutoClaim.AutoClaimApp()
    app.withdraw()
    for var in (app.staff_vi_var, app.ot_by_var, app.ot_manager_var):
        var.set("")
    ot_form = _filled_ot_form(tmp_path / "ot.docx")
    picks = iter([str(path), str(ot_form)])
    monkeypatch.setattr(AutoClaim.filedialog, "askopenfilename", lambda **_k: next(picks))
    app.browse_template()
    assert app.staff_vi_var.get() == "Trần B"
    assert app.staff_en_var.get() == "Tran B"
    assert app.emp_code_var.get() == "777"
    assert app.branch_var.get() == "Q1"
    app.browse_ot_template()
    assert app.ot_by_var.get() == "Nguyễn Văn A"
    assert app.ot_manager_var.get() == "Trần B"
    app.destroy()
