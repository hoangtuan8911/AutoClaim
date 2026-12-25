from pathlib import Path

import pdfplumber

import autoclaim_core as core

ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / "Huong_dan_AutoClaim.pdf"


def test_guide_pdf_covers_install_settings_claim_and_ot():
    assert GUIDE.is_file()
    with pdfplumber.open(GUIDE) as pdf:
        text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    for phrase in (
        "Hướng dẫn sử dụng AutoClaim",
        "1. Cài đặt",
        "2. Cấu hình lần đầu",
        "3. Claim công tác",
        "4. OT Claim",
        "Lịch sử",
        "07:15",
        "Thêm ngày OT",
    ):
        assert phrase in text


def test_guide_sits_beside_the_app():
    path = core.app_paths(ROOT)["guide"]
    assert path.name == "Huong_dan_AutoClaim.pdf"
    assert path.is_file()
