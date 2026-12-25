export const REASONS = ["Công ty chưa duyệt", "Thiếu chứng từ", "Chuyển thiếu", "Khác"];

export function parseTrackDate(text) {
  const raw = String(text || "").trim();
  const match = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(raw);
  if (!match) return null;
  const day = Number(match[1]);
  const month = Number(match[2]);
  const year = Number(match[3]);
  const date = new Date(year, month - 1, day);
  if (date.getFullYear() !== year || date.getMonth() !== month - 1 || date.getDate() !== day) return null;
  return date;
}

export function expectedDateIssue(text) {
  return parseTrackDate(text) ? "" : "Nhập ngày dự kiến nhận dd/mm/yyyy.";
}

function dayOnly(date) {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate());
}

function roundHours(value) {
  return Math.round(value * 100) / 100;
}

function breakHours(text) {
  const match = /^(\d{1,2}):(\d{2})$/.exec(String(text || "").trim());
  if (!match) return 0;
  return Number(match[1]) + Number(match[2]) / 60;
}

export function jobDueAmount(rows, allowance) {
  let total = 0;
  for (const row of rows || []) {
    if (row.manual) {
      for (const value of Object.values(row.amounts || {})) total += Number(value) || 0;
    } else if (row.company !== "N/A") {
      total += row.allowance == null ? (Number(allowance) || 0) : (Number(row.allowance) || 0);
    }
  }
  return total;
}

export function otFileHours(file, breakTime) {
  const raw = (file.rows || []).reduce((sum, span) => sum + (span.end - span.start) / 3600000, 0);
  return roundHours(Math.max(0, raw - breakHours(breakTime)));
}

export function makeJobItem(payload, expectedDate, exportedAt) {
  return {
    id: "job-" + exportedAt,
    kind: "job",
    exported_at: exportedAt,
    label: payload.label || "Job",
    due_amount: payload.due_amount || 0,
    expected_date: expectedDate,
    receipts: [],
    reason: "",
    reason_note: "",
    wait_more: true,
    status: "open",
  };
}

export function makeOtItem(lines, expectedDate, exportedAt, label) {
  return {
    id: "ot-" + exportedAt,
    kind: "ot",
    exported_at: exportedAt,
    label: label || "OT",
    expected_date: expectedDate,
    lines: (lines || []).map((line) => ({
      request_date: line.request_date || "",
      description: line.description || "",
      hours: Number(line.hours) || 0,
      received: false,
    })),
    receipts: [],
    reason: "",
    reason_note: "",
    wait_more: true,
    status: "open",
  };
}

export function jobReceived(item) {
  return (item.receipts || []).reduce((sum, receipt) => sum + (Number(receipt.amount) || 0), 0);
}

export function jobWaiting(item) {
  if (!item || item.status !== "open") return 0;
  return Math.max(0, (Number(item.due_amount) || 0) - jobReceived(item));
}

export function otReceivedHours(item) {
  return roundHours((item.lines || []).filter((line) => line.received).reduce((sum, line) => sum + (Number(line.hours) || 0), 0));
}

export function otWaitingHours(item) {
  if (!item || item.status !== "open") return 0;
  return roundHours((item.lines || []).filter((line) => !line.received).reduce((sum, line) => sum + (Number(line.hours) || 0), 0));
}

export function itemWaiting(item) {
  return item.kind === "ot" ? otWaitingHours(item) : jobWaiting(item);
}

export function needsMore(item) {
  return Boolean(item && item.status === "open" && itemWaiting(item) > 0);
}

export function isOverdue(item, today) {
  if (!needsMore(item)) return false;
  const expected = parseTrackDate(item.expected_date);
  if (!expected) return false;
  return dayOnly(today) > dayOnly(expected);
}

export function waitingTotals(items) {
  let job = 0;
  let ot = 0;
  for (const item of items || []) {
    if (item.kind === "ot") ot += otWaitingHours(item);
    else job += jobWaiting(item);
  }
  return { job, ot: roundHours(ot) };
}

export function viewItems(items, view, today) {
  const list = items || [];
  if (view === "overdue") return list.filter((item) => isOverdue(item, today));
  if (view === "received") {
    return list.filter((item) => (item.kind === "ot" ? otReceivedHours(item) > 0 : jobReceived(item) > 0));
  }
  return list.filter((item) => needsMore(item));
}

function cloneItem(item) {
  return JSON.parse(JSON.stringify(item));
}

function incompleteIssue(reason, expectedDate, waitMore) {
  if (!REASONS.includes(reason)) return "Chọn lý do.";
  if (waitMore !== true && waitMore !== false) return "Chọn chờ nhận thêm Có hoặc Không.";
  return waitMore ? expectedDateIssue(expectedDate) : "";
}

export function applyJobReceipt(item, receipt) {
  const next = cloneItem(item);
  const amount = Number(receipt.amount);
  if (!(amount > 0)) return { ok: false, message: "Số tiền đợt nhận phải lớn hơn 0.", item };
  next.receipts = [...(next.receipts || []), { at: receipt.at, amount }];
  if (jobReceived(next) >= (Number(next.due_amount) || 0)) {
    next.status = "paid";
    next.wait_more = false;
    next.reason = "";
    return { ok: true, item: next };
  }
  const issue = incompleteIssue(receipt.reason, receipt.expected_date, receipt.wait_more);
  if (issue) return { ok: false, message: issue, item };
  next.reason = receipt.reason;
  next.reason_note = receipt.reason === "Khác" ? String(receipt.reason_note || "") : "";
  if (receipt.wait_more) next.expected_date = receipt.expected_date;
  next.wait_more = receipt.wait_more;
  next.status = receipt.wait_more ? "open" : "closed";
  return { ok: true, item: next };
}

export function applyOtReceipt(item, receipt) {
  const next = cloneItem(item);
  const indexes = [...new Set(receipt.line_indexes || [])].filter((index) => next.lines[index] && !next.lines[index].received);
  if (!indexes.length) return { ok: false, message: "Chọn ít nhất một dòng chưa nhận.", item };
  for (const index of indexes) next.lines[index].received = true;
  next.receipts = [...(next.receipts || []), { at: receipt.at, line_indexes: indexes }];
  if (next.lines.every((line) => line.received)) {
    next.status = "paid";
    next.wait_more = false;
    next.reason = "";
    return { ok: true, item: next };
  }
  const issue = incompleteIssue(receipt.reason, receipt.expected_date, receipt.wait_more);
  if (issue) return { ok: false, message: issue, item };
  next.reason = receipt.reason;
  next.reason_note = receipt.reason === "Khác" ? String(receipt.reason_note || "") : "";
  if (receipt.wait_more) next.expected_date = receipt.expected_date;
  next.wait_more = receipt.wait_more;
  next.status = receipt.wait_more ? "open" : "closed";
  return { ok: true, item: next };
}

export function closeNote(item) {
  if (item && item.status === "closed") return "";
  return needsMore(item) ? "Cần chờ thu thêm" : "Không cần chờ thu thêm";
}
