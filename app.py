import time
import json
from datetime import datetime, date, timedelta

import streamlit as st
import firebase_admin
from firebase_admin import credentials, db

st.set_page_config(page_title="TKB Todo App", page_icon="📋", layout="centered")

KNOWN_NAMES = ["David Phu", "Ben Pham", "Ace Nguyen", "Triton Vo"]

DIALOG_FLAGS = ("done_target", "delay_target", "confirm_delete", "edit_target")


# ============================================================
# FIREBASE — đọc/ghi task qua Firebase Realtime Database
# ============================================================
@st.cache_resource
def get_ref():
    if not firebase_admin._apps:
        cred = credentials.Certificate(dict(st.secrets["firebase_service_account"]))
        firebase_admin.initialize_app(cred, {"databaseURL": st.secrets["firebase_db_url"]})
    return db.reference("tasks")


def load_tasks():
    data = get_ref().get()
    if not data:
        return []
    return list(data.values()) if isinstance(data, dict) else data


def upsert_task(t):
    get_ref().child(str(t["id"])).set(t)


def refresh():
    st.session_state.tasks = load_tasks()


def clear_dialog_flags():
    for k in DIALOG_FLAGS:
        st.session_state[k] = None


# ============================================================
# HELPERS — giữ nguyên logic từ bản Tkinter
# ============================================================
def safe_parse(s):
    try:
        return datetime.strptime(s, "%d/%m/%Y")
    except Exception:
        return datetime.min


def get_status_color(lead_str):
    try:
        d = (datetime.strptime(lead_str, "%d/%m/%Y").date() - date.today()).days
        if d < 0:
            return "#d93025"
        if d == 0:
            return "#fbbc04"
        return "#f29900" if d <= 3 else "#1e8e3e"
    except Exception:
        return "#7f8c8d"


def get_week_bucket(done_date_str):
    try:
        if not done_date_str or len(str(done_date_str)) < 10:
            return "Khác"
        done_date = datetime.strptime(done_date_str, "%d/%m/%Y").date()
        today = date.today()
        delta_days = (today - done_date).days
        if delta_days < 0:
            return "Tương lai"
        today_monday = today - timedelta(days=today.weekday())
        done_monday = done_date - timedelta(days=done_date.weekday())
        weeks_ago = (today_monday - done_monday).days // 7
        if weeks_ago == 0:
            return "Tuần này"
        if weeks_ago == 1:
            return "Tuần trước"
        done_sunday = done_monday + timedelta(days=6)
        return f"Từ {done_monday.strftime('%d/%m/%Y')} đến {done_sunday.strftime('%d/%m/%Y')}"
    except Exception:
        return "Khác"


def bucket_sort_key(name):
    if name == "Tuần này":
        return (0, "")
    if name == "Tuần trước":
        return (1, "")
    if name == "Tương lai":
        return (2, "")
    if name == "Khác":
        return (9, "")
    return (3, name)


# ============================================================
# MẬT KHẨU — chặn truy cập công khai vì app chứa dữ liệu công việc nội bộ
# ============================================================
def check_password():
    if "authed" not in st.session_state:
        st.session_state.authed = False
    if st.session_state.authed:
        return True
    st.title("📋 TKB Todo App")
    if "app_password" not in st.secrets:
        st.error("Chưa cấu hình `app_password` trong Streamlit Secrets.")
        return False
    pw = st.text_input("Mật khẩu", type="password")
    if st.button("Đăng nhập", type="primary"):
        if pw and pw == st.secrets["app_password"]:
            st.session_state.authed = True
            st.rerun()
        else:
            st.error("Sai mật khẩu.")
    return False


if not check_password():
    st.stop()

if "tasks" not in st.session_state:
    refresh()
for k in DIALOG_FLAGS:
    if k not in st.session_state:
        st.session_state[k] = None


# ============================================================
# DIALOGS
# ============================================================
@st.dialog("Ghi chú khi hoàn thành")
def mark_done_dialog(task_id):
    comment = st.text_area("Ghi chú (không bắt buộc)")
    c1, c2 = st.columns(2)
    if c1.button("Lưu & Done", type="primary"):
        t = next((x for x in st.session_state.tasks if str(x["id"]) == str(task_id)), None)
        if t:
            t["status"] = "done"
            t["done"] = date.today().strftime("%d/%m/%Y")
            if comment.strip():
                t.setdefault("history", []).append(f"{date.today().strftime('%d/%m')} [DONE NOTE]: {comment.strip()}")
            upsert_task(t)
            refresh()
        clear_dialog_flags()
        st.rerun()
    if c2.button("Huỷ"):
        st.session_state[f"done_{task_id}"] = False
        clear_dialog_flags()
        st.rerun()


@st.dialog("Dời ngày task")
def delay_dialog(task_id):
    t = next((x for x in st.session_state.tasks if str(x["id"]) == str(task_id)), None)
    if not t:
        clear_dialog_flags()
        st.rerun()
        return
    cur_date = datetime.strptime(t["lead"], "%d/%m/%Y").date()
    new_date = st.date_input("Ngày mới", value=cur_date, format="DD/MM/YYYY")
    reason = st.text_input("Lý do delay", value=t.get("reason", ""))
    c1, c2 = st.columns(2)
    if c1.button("Lưu thay đổi", type="primary"):
        nd = new_date.strftime("%d/%m/%Y")
        date_changed = nd != t["lead"]
        if date_changed and not reason.strip():
            st.warning("Vui lòng nhập lý do dời ngày.")
        else:
            if date_changed or reason.strip() != t.get("reason", ""):
                log = f"{date.today().strftime('%d/%m')} dời {t['lead'][:5]}->{nd[:5]}: {reason.strip() or 'N/A'}"
                t.setdefault("history", []).append(log)
                t["lead"], t["reason"] = nd, reason.strip()
            upsert_task(t)
            refresh()
            clear_dialog_flags()
            st.rerun()
    if c2.button("Huỷ"):
        clear_dialog_flags()
        st.rerun()


@st.dialog("Sửa task")
def edit_dialog(task_id):
    t = next((x for x in st.session_state.tasks if str(x["id"]) == str(task_id)), None)
    if not t:
        clear_dialog_flags()
        st.rerun()
        return
    new_text = st.text_area("Nội dung", value=t.get("task", ""), height=100)
    current_pic = t.get("pic", "")
    options = KNOWN_NAMES + ["Khác"]
    default_idx = options.index(current_pic) if current_pic in KNOWN_NAMES else len(options) - 1
    pic_choice = st.selectbox("Giao cho", options, index=default_idx)
    custom_pic = current_pic if (pic_choice == "Khác" and current_pic not in KNOWN_NAMES) else ""
    if pic_choice == "Khác":
        custom_pic = st.text_input("Tên khác", value=custom_pic)
    c1, c2 = st.columns(2)
    if c1.button("Lưu", type="primary"):
        text = new_text.strip()
        pic = custom_pic.strip() if pic_choice == "Khác" else pic_choice
        if not text:
            st.warning("Nội dung không được để trống.")
        else:
            t["task"], t["pic"] = text, pic
            upsert_task(t)
            refresh()
            clear_dialog_flags()
            st.rerun()
    if c2.button("Huỷ"):
        clear_dialog_flags()
        st.rerun()


@st.dialog("Xác nhận xoá")
def confirm_delete_dialog(task_id):
    t = next((x for x in st.session_state.tasks if str(x["id"]) == str(task_id)), None)
    if t:
        pic = t.get("pic", "")
        preview = t.get("task", "")[:80]
        st.write(f"Xoá task: **{(pic + ': ') if pic else ''}{preview}** ?")
    c1, c2 = st.columns(2)
    if c1.button("Xoá", type="primary"):
        # Soft delete (đổi status thay vì xoá hẳn key) - để khớp với app desktop, tránh
        # task bị "sống lại" nếu app desktop đang offline lúc bị xoá bên này.
        if t:
            t["status"] = "deleted"
            upsert_task(t)
        refresh()
        clear_dialog_flags()
        st.rerun()
    if c2.button("Huỷ"):
        clear_dialog_flags()
        st.rerun()


if st.session_state.get("done_target"):
    mark_done_dialog(st.session_state["done_target"])
elif st.session_state.get("delay_target"):
    delay_dialog(st.session_state["delay_target"])
elif st.session_state.get("edit_target"):
    edit_dialog(st.session_state["edit_target"])
elif st.session_state.get("confirm_delete"):
    confirm_delete_dialog(st.session_state["confirm_delete"])


# ============================================================
# HEADER
# ============================================================
h1, h2 = st.columns([4, 1])
h1.title("📋 TKB Todo App")
if h2.button("Đăng xuất"):
    st.session_state.authed = False
    st.rerun()

with st.expander("⬆️ Nhập dữ liệu từ file tasks_data.json cũ (chỉ cần làm 1 lần)"):
    uploaded = st.file_uploader("Chọn file JSON", type="json")
    if uploaded and st.button("Nhập vào Firebase"):
        try:
            old_data = json.load(uploaded)
            existing_ids = {str(t["id"]) for t in st.session_state.tasks}
            added = 0
            for t in old_data:
                if str(t.get("id")) not in existing_ids:
                    t.setdefault("history", [])
                    t.setdefault("reason", "")
                    t.pop("event_sent", None)  # field cũ của tính năng Outlook, không dùng ở bản web
                    upsert_task(t)
                    added += 1
            refresh()
            st.success(f"Đã nhập {added} task mới từ file cũ.")
            st.rerun()
        except Exception as e:
            st.error(f"Lỗi đọc file: {e}")


# ============================================================
# THÊM TASK MỚI
# ============================================================
st.subheader("➕ Thêm task mới")
new_text = st.text_area("Nội dung task", height=70, key="new_task_text")
c1, c2 = st.columns(2)
with c1:
    new_date = st.date_input("Hạn", value=date.today(), format="DD/MM/YYYY", key="new_task_date")
with c2:
    pic_choice = st.selectbox("Giao cho", KNOWN_NAMES + ["Khác"], key="new_task_pic_choice")
new_custom_pic = ""
if pic_choice == "Khác":
    new_custom_pic = st.text_input("Tên khác", key="new_task_custom_pic")

if st.button("➕ Thêm task", type="primary"):
    text = new_text.strip()
    pic = new_custom_pic.strip() if pic_choice == "Khác" else pic_choice
    if not text:
        st.warning("Nhập nội dung task trước đã.")
    elif pic_choice == "Khác" and not pic:
        st.warning("Nhập tên người được giao.")
    else:
        new_task = {
            "id": str(int(time.time() * 1000)),
            "pic": pic,
            "task": text,
            "lead": new_date.strftime("%d/%m/%Y"),
            "original_due": new_date.strftime("%d/%m/%Y"),
            "status": "pending",
            "history": [],
            "reason": "",
        }
        upsert_task(new_task)
        refresh()
        st.success("Đã thêm task!")
        st.rerun()

st.divider()


# ============================================================
# RENDER PENDING ROW
# ============================================================
def render_pending_row(t):
    with st.container(border=True):
        cols = st.columns([0.4, 3, 1.4])
        with cols[0]:
            done_clicked = st.checkbox("", key=f"done_{t['id']}")
        with cols[1]:
            pic = t.get("pic", "")
            st.markdown(f"**{pic}**: {t['task']}" if pic else t["task"])
            hist = t.get("history", [])
            if hist:
                st.markdown(
                    "<br>".join(f"<span style='color:#d93025;font-size:0.78em'>• {h}</span>" for h in hist),
                    unsafe_allow_html=True,
                )
        with cols[2]:
            color = get_status_color(t.get("lead", ""))
            disp = "Hôm nay" if t.get("lead") == date.today().strftime("%d/%m/%Y") else t.get("lead", "")
            st.markdown(
                f"<div style='background:{color};color:white;padding:2px 8px;border-radius:4px;"
                f"text-align:center;font-size:0.85em;margin-bottom:6px'>{disp}</div>",
                unsafe_allow_html=True,
            )
            b1, b2, b3 = st.columns(3)
            if b1.button("✏️", key=f"edit_{t['id']}", help="Sửa nội dung / PIC"):
                clear_dialog_flags()
                st.session_state.edit_target = t["id"]
                st.rerun()
            if b2.button("📅", key=f"delay_{t['id']}", help="Dời ngày"):
                clear_dialog_flags()
                st.session_state.delay_target = t["id"]
                st.rerun()
            if b3.button("🗑️", key=f"del_{t['id']}", help="Xoá"):
                clear_dialog_flags()
                st.session_state.confirm_delete = t["id"]
                st.rerun()
        if done_clicked and st.session_state.get("done_target") != t["id"]:
            clear_dialog_flags()
            st.session_state.done_target = t["id"]
            st.rerun()


# ============================================================
# RENDER COMPLETED ROW
# ============================================================
def render_done_row(t):
    with st.container(border=True):
        due = t.get("lead", "??/??")
        done = t.get("done", "??/??")
        org_due = t.get("original_due", due)
        try:
            diff = (datetime.strptime(done, "%d/%m/%Y").date() - datetime.strptime(org_due, "%d/%m/%Y").date()).days
            if diff > 0:
                st_txt, st_color = f"Trễ {diff}d", "#d93025"
            elif diff < 0:
                st_txt, st_color = f"Sớm {abs(diff)}d", "#1a73e8"
            else:
                st_txt, st_color = "Đúng hạn", "#1e8e3e"
        except Exception:
            st_txt, st_color = "?", "#5f6368"

        pic = t.get("pic", "")
        st.markdown(f"**{pic}**: ~~{t['task']}~~" if pic else f"~~{t['task']}~~")
        st.markdown(
            f"<span style='color:#9aa0a6;font-size:0.8em'>Hạn gốc: {org_due} · Done: {done}</span> "
            f"<span style='background:{st_color};color:white;padding:1px 6px;border-radius:4px;font-size:0.75em'>{st_txt}</span>",
            unsafe_allow_html=True,
        )
        for h in t.get("history", []):
            st.markdown(f"<span style='color:#9aa0a6;font-size:0.78em'>• {h}</span>", unsafe_allow_html=True)

        b1, b2 = st.columns(2)
        if b1.button("↩️ Mở lại", key=f"reopen_{t['id']}"):
            t["status"] = "pending"
            t.pop("done", None)
            upsert_task(t)
            refresh()
            st.rerun()
        if b2.button("🗑️ Xoá", key=f"del_done_{t['id']}"):
            clear_dialog_flags()
            st.session_state.confirm_delete = t["id"]
            st.rerun()


# ============================================================
# TABS
# ============================================================
pending = sorted(
    [t for t in st.session_state.tasks if t.get("status") == "pending"],
    key=lambda t: safe_parse(t.get("lead")),
)
completed = [t for t in st.session_state.tasks if t.get("status") == "done"]

tab1, tab2 = st.tabs([f"📋 Đang chờ ({len(pending)})", f"✅ Hoàn thành ({len(completed)})"])

with tab1:
    if not pending:
        st.caption("Không có task nào đang chờ 🎉")
    for t in pending:
        render_pending_row(t)

with tab2:
    search = st.text_input("🔍 Tìm kiếm", key="search_completed")
    filtered = completed
    if search.strip():
        kw = search.strip().lower()
        filtered = [
            t for t in completed
            if kw in f"{t.get('task','')} {t.get('pic','')} {' '.join(t.get('history', []))}".lower()
        ]

    if not filtered:
        st.caption("Không có kết quả." if search.strip() else "Chưa có task nào hoàn thành.")

    groups = {}
    for t in filtered:
        groups.setdefault(get_week_bucket(t.get("done", "")), []).append(t)

    for name in sorted(groups.keys(), key=bucket_sort_key):
        items = sorted(groups[name], key=lambda t: safe_parse(t.get("done")), reverse=True)
        with st.expander(f"{name.upper()} ({len(items)})", expanded=(name == "Tuần này" or bool(search.strip()))):
            for t in items:
                render_done_row(t)
