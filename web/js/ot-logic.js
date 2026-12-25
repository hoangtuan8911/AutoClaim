export const MAX_TIME_ROWS = 4;
export const HISTORY_LIMIT = 10;
export const DEFAULT_BREAK = "01:00";
export const DEFAULT_WINDOW_START = "07:15";
export const DEFAULT_WINDOW_END = "18:15";

export function parseDate(text) {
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

export function parseClock(text) {
  const match = /^(\d{1,2}):(\d{2})$/.exec(String(text || "").trim());
  if (!match) return null;
  const hour = Number(match[1]);
  const minute = Number(match[2]);
  if (hour > 23 || minute > 59) return null;
  return { hour, minute };
}

export function formatClock(value) {
  return String(value.hour).padStart(2, "0") + ":" + String(value.minute).padStart(2, "0");
}

export function clockChoices(start, end) {
  const found = [];
  let cursor = start.hour * 60 + start.minute;
  const stop = end.hour * 60 + end.minute;
  while (cursor <= stop) {
    found.push(formatClock({ hour: Math.floor(cursor / 60), minute: cursor % 60 }));
    cursor += 15;
  }
  return found;
}

export const TIME_CHOICES = clockChoices({ hour: 0, minute: 0 }, { hour: 23, minute: 45 });
export const BREAK_CHOICES = clockChoices({ hour: 0, minute: 0 }, { hour: 3, minute: 0 });

export function clockIssue(text, choices) {
  const parsed = parseClock(text);
  if (!parsed) return "Giờ sai. Dùng HH:MM.";
  if (!choices.includes(formatClock(parsed))) return "Giờ phải là bước 15 phút.";
  return "";
}

// "10" -> "10:00", "730" / "7h30" -> "07:30". Anything else stays as typed.
export function tidyClock(text) {
  const clean = String(text || "").trim();
  const match = /^(\d{1,2})(?:\s*[:h.]\s*(\d{2})|(\d{2}))?$/i.exec(clean) || /^(\d{1,2})h$/i.exec(clean);
  if (!match) return clean;
  const parsed = parseClock(match[1] + ":" + (match[2] || match[3] || "00"));
  return parsed ? formatClock(parsed) : clean;
}

export function parseDateList(text) {
  const found = [];
  const bad = [];
  const seen = new Set();
  for (const token of String(text || "").split(/[;\n,]+/)) {
    const clean = token.trim();
    if (!clean) continue;
    const parsed = parseDate(clean);
    if (!parsed) {
      bad.push(clean);
      continue;
    }
    const key = dateKey(parsed);
    if (seen.has(key)) continue;
    seen.add(key);
    found.push(parsed);
  }
  return { dates: found, bad };
}

export function joinDateList(dates) {
  return [...dates].sort((a, b) => a - b).map(formatDate).join(";");
}

export function holidayColumns(text) {
  const columns = Array.from({ length: 12 }, () => []);
  for (const date of parseDateList(text).dates) columns[date.getMonth()].push(date);
  for (const column of columns) column.sort((a, b) => a - b);
  return columns;
}

export function addHoliday(text, raw) {
  const parsed = parseDate(raw);
  if (!parsed) return { ok: false, message: "Nhập ngày dd/mm/yyyy.", text };
  const dates = parseDateList(text).dates;
  if (dates.some((date) => dateKey(date) === dateKey(parsed))) {
    return { ok: false, message: "Ngày này đã có.", text };
  }
  dates.push(parsed);
  return { ok: true, text: joinDateList(dates) };
}

export function removeHoliday(text, key) {
  return joinDateList(parseDateList(text).dates.filter((date) => dateKey(date) !== key));
}

export function holidayChip(date, years) {
  const dayMonth = String(date.getDate()).padStart(2, "0") + "/" + String(date.getMonth() + 1).padStart(2, "0");
  return years.size > 1 ? dayMonth + "/" + date.getFullYear() : dayMonth;
}

export function formatDate(date) {
  return String(date.getDate()).padStart(2, "0") + "/" + String(date.getMonth() + 1).padStart(2, "0") + "/" + date.getFullYear();
}

export function dateKey(date) {
  return date.getFullYear() + "-" + String(date.getMonth() + 1).padStart(2, "0") + "-" + String(date.getDate()).padStart(2, "0");
}

export function combine(date, clock) {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate(), clock.hour, clock.minute, 0, 0);
}

export function addDays(date, days) {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate() + days);
}

export function buildReason(job, customer, workOrder) {
  const a = String(job || "").trim();
  const b = String(customer || "").trim();
  const c = String(workOrder || "").trim();
  if (!a || !b || !c) return "";
  return a + " cho " + b + " - Work order: " + c;
}

export function pdfNameFor(day) {
  const y = day.getFullYear();
  const m = String(day.getMonth() + 1).padStart(2, "0");
  const d = String(day.getDate()).padStart(2, "0");
  return y + "_" + m + "_" + d + "_OT Form.pdf";
}

export function endDateForCount(start, count) {
  const n = Number(count);
  if (!start || !Number.isInteger(n) || n < 1) return null;
  return addDays(start, n - 1);
}

export function spanDayCount(start, end) {
  if (!start || !end || end < start) return null;
  return Math.round((dayOnly(end) - dayOnly(start)) / 86400000) + 1;
}

function dayOnly(date) {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate());
}

export function spanKind(start, end) {
  const days = Math.round((dayOnly(end) - dayOnly(start)) / 86400000);
  if (days <= 0) return "same";
  if (days === 1) return "next_day";
  return "longer";
}

export function isFullOtDay(day, holidays, makeup, flags) {
  const key = dateKey(day);
  if (flags && Object.prototype.hasOwnProperty.call(flags, key)) {
    if (flags[key]) return true;
  } else if ((holidays || []).some((item) => dateKey(item) === key)) {
    return true;
  }
  const weekday = day.getDay();
  const makeupHit = (makeup || []).some((item) => dateKey(item) === key);
  if ((weekday === 0 || weekday === 6) && !makeupHit) return true;
  return false;
}

function clipOffice(start, end, winStart, winEnd) {
  const kept = [];
  const removed = [];
  const overlapStart = start > winStart ? start : winStart;
  const overlapEnd = end < winEnd ? end : winEnd;
  if (overlapStart < overlapEnd) removed.push({ start: overlapStart, end: overlapEnd });
  if (start < winStart) {
    const keptEnd = end < winStart ? end : winStart;
    if (start < keptEnd) kept.push({ start, end: keptEnd });
  }
  if (end > winEnd) {
    const keptStart = start > winEnd ? start : winEnd;
    if (keptStart < end) kept.push({ start: keptStart, end });
  }
  return { kept, removed };
}

function daySlices(start, end) {
  const slices = [];
  let cursor = start;
  while (cursor < end) {
    const midnight = new Date(cursor.getFullYear(), cursor.getMonth(), cursor.getDate() + 1);
    const stop = end < midnight ? end : midnight;
    if (cursor < stop) slices.push({ day: dayOnly(cursor), span: { start: cursor, end: stop } });
    cursor = stop;
  }
  return slices;
}

function mergeSpans(spans) {
  const ordered = [...spans].sort((a, b) => a.start - b.start || a.end - b.end);
  if (!ordered.length) return [];
  const merged = [{ start: ordered[0].start, end: ordered[0].end }];
  for (const span of ordered.slice(1)) {
    const last = merged[merged.length - 1];
    if (span.start <= last.end) {
      if (span.end > last.end) last.end = span.end;
    } else {
      merged.push({ start: span.start, end: span.end });
    }
  }
  return merged;
}

function coveredDays(start, end) {
  const days = [];
  let day = dayOnly(start);
  let last = dayOnly(end);
  if (end.getHours() === 0 && end.getMinutes() === 0 && end.getSeconds() === 0 && last > day) {
    last = addDays(last, -1);
  }
  while (day <= last) {
    days.push(day);
    day = addDays(day, 1);
  }
  return days;
}

export function formatSpan(span) {
  const fmt = (value) => formatDate(value) + " " + String(value.getHours()).padStart(2, "0") + ":" + String(value.getMinutes()).padStart(2, "0");
  return fmt(span.start) + " → " + fmt(span.end);
}

function cutMessage(windowStart, windowEnd, removed, kept) {
  const lines = ["Đã bỏ giờ nằm trong khung " + formatClock(windowStart) + "–" + formatClock(windowEnd) + ":"];
  for (const span of removed) lines.push("• " + formatSpan(span));
  lines.push("Giữ lại:");
  for (const span of kept) lines.push("• " + formatSpan(span));
  return lines.join("\n");
}

function makeFile(day, rows, removed, holidays, makeup, flags) {
  return {
    day,
    rows: mergeSpans(rows),
    removed: mergeSpans(removed),
    holiday: isFullOtDay(day, holidays, makeup, flags),
    pdf_name: pdfNameFor(day),
    request_date: formatDate(day),
    from_date: "",
    to_date: "",
  };
}

function stampFileDates(file) {
  if (!file.rows.length) {
    file.from_date = formatDate(file.day);
    file.to_date = formatDate(file.day);
    return file;
  }
  file.from_date = formatDate(file.rows[0].start);
  file.to_date = formatDate(file.rows[file.rows.length - 1].end);
  file.request_date = formatDate(file.day);
  return file;
}

export function calculate(start, end, holidays, makeup, flags, mode, windowStart, windowEnd) {
  const plan = {
    code: "",
    message: "",
    kind: "",
    mode: "",
    need_choice: false,
    forced_split: false,
    files: [],
    skipped: [],
    days: [],
    notices: [],
  };
  const holidayDates = holidays || [];
  const makeupDates = makeup || [];
  const flagMap = flags || {};
  const winStart = windowStart || parseClock(DEFAULT_WINDOW_START);
  const winEnd = windowEnd || parseClock(DEFAULT_WINDOW_END);
  if (!(end > start)) {
    plan.code = "bad_range";
    plan.message = "Giờ kết thúc phải sau giờ bắt đầu.";
    return plan;
  }
  plan.kind = spanKind(start, end);
  if (plan.kind === "next_day" && mode !== "keep" && mode !== "split") {
    plan.need_choice = true;
    plan.message = "Ca này kéo sang ngày hôm sau.";
    return plan;
  }
  if (plan.kind === "longer") {
    plan.mode = "split";
    plan.forced_split = true;
    plan.message = "Ca này dài hơn một đêm. App tách mỗi ngày một file.";
  } else if (plan.kind === "same") {
    plan.mode = "same";
  } else {
    plan.mode = mode;
  }

  const perDay = {};
  for (const piece of daySlices(start, end)) {
    const key = dateKey(piece.day);
    if (!perDay[key]) perDay[key] = { day: piece.day, kept: [], removed: [] };
    if (isFullOtDay(piece.day, holidayDates, makeupDates, flagMap)) {
      perDay[key].kept.push(piece.span);
      continue;
    }
    const clipped = clipOffice(
      piece.span.start,
      piece.span.end,
      combine(piece.day, winStart),
      combine(piece.day, winEnd),
    );
    perDay[key].kept.push(...clipped.kept);
    perDay[key].removed.push(...clipped.removed);
  }

  const days = coveredDays(start, end);
  plan.days = days.map((day) => ({ date: day, holiday: isFullOtDay(day, holidayDates, makeupDates, flagMap) }));

  if (plan.mode === "same" || plan.mode === "keep") {
    const kept = [];
    const removed = [];
    for (const day of days) {
      const bucket = perDay[dateKey(day)] || { kept: [], removed: [] };
      kept.push(...bucket.kept);
      removed.push(...bucket.removed);
    }
    const rows = mergeSpans(kept);
    if (rows.length) {
      plan.files.push(stampFileDates({
        day: dayOnly(start),
        rows,
        removed: mergeSpans(removed),
        holiday: isFullOtDay(dayOnly(start), holidayDates, makeupDates, flagMap),
        pdf_name: pdfNameFor(dayOnly(start)),
        request_date: formatDate(dayOnly(start)),
        from_date: "",
        to_date: "",
      }));
    }
  } else {
    for (const day of days) {
      const bucket = perDay[dateKey(day)] || { kept: [], removed: [] };
      const item = stampFileDates(makeFile(day, bucket.kept, bucket.removed, holidayDates, makeupDates, flagMap));
      if (item.rows.length) plan.files.push(item);
      else if (item.removed.length) {
        item.pdf_name = "";
        plan.skipped.push(item);
      }
    }
  }

  plan.kept = plan.files.flatMap((item) => item.rows);
  plan.removed = [...plan.files, ...plan.skipped].flatMap((item) => item.removed);

  if (plan.files.some((item) => item.rows.length > MAX_TIME_ROWS)) {
    plan.code = "too_many_rows";
    plan.message = "Form chỉ chứa 4 dòng giờ.";
    return plan;
  }
  if (!plan.files.length) {
    plan.code = "inside_window";
    plan.message = "Khoảng giờ này nằm trong khung " + formatClock(winStart) + "–" + formatClock(winEnd) + " nên không có OT. App không tạo file.";
    return plan;
  }
  if (plan.removed.length && !plan.message) {
    plan.message = cutMessage(winStart, winEnd, plan.removed, plan.kept);
  }
  return plan;
}

export function batchFiles(plans, windowStart, windowEnd) {
  const result = {
    code: "",
    message: "",
    kind: "batch",
    mode: "batch",
    need_choice: false,
    forced_split: false,
    files: [],
    skipped: [],
    days: [],
    notices: [],
    removed: [],
    kept: [],
  };
  const list = plans || [];
  if (list.some((plan) => plan.need_choice)) {
    result.need_choice = true;
    result.message = "Ca này kéo sang ngày hôm sau.";
    return result;
  }
  if (list.some((plan) => plan.code === "bad_range")) {
    result.code = "bad_range";
    result.message = "Giờ kết thúc phải sau giờ bắt đầu.";
    return result;
  }
  if (list.some((plan) => plan.code === "too_many_rows")) {
    result.code = "too_many_rows";
    result.message = "Form chỉ chứa 4 dòng giờ.";
    return result;
  }
  const seen = {};
  for (const plan of list) {
    result.days.push(...(plan.days || []));
    result.skipped.push(...(plan.skipped || []));
    if (plan.forced_split) result.forced_split = true;
    if (plan.code === "inside_window" && plan.message) result.notices.push(plan.message);
    for (const item of plan.files || []) {
      if (seen[item.pdf_name]) {
        result.code = "duplicate";
        result.message = "Ngày " + formatDate(item.day) + " bị trùng. Không tạo file.";
        result.files = [];
        return result;
      }
      seen[item.pdf_name] = item.day;
      result.files.push(item);
      result.removed.push(...item.removed);
      result.kept.push(...item.rows);
    }
  }
  if (!result.files.length) {
    result.code = "inside_window";
    result.message = result.notices[0] || "Không có OT. App không tạo file.";
    return result;
  }
  if (result.removed.length) {
    result.message = cutMessage(
      windowStart || parseClock(DEFAULT_WINDOW_START),
      windowEnd || parseClock(DEFAULT_WINDOW_END),
      result.removed,
      result.kept,
    );
  }
  return result;
}

export function historyLabel(forms) {
  if (!forms || !forms.length) return "OT";
  const first = forms[0];
  const parts = [
    String(first.start_date || "").trim() || "Không ngày",
    String(first.customer || "").trim(),
    String(first.wo || "").trim(),
  ].filter(Boolean);
  let label = parts.join(" · ");
  if (forms.length > 1) label += " · " + forms.length + " form";
  return label;
}

export function rememberOtExport(items, forms, savedAt) {
  const entry = { saved_at: savedAt, label: historyLabel(forms), forms };
  return [entry, ...(items || [])].slice(0, HISTORY_LIMIT);
}

export function exportBlockMessage(files) {
  for (const item of files || []) {
    if ((item.rows || []).length > MAX_TIME_ROWS) return "Form chỉ chứa 4 dòng giờ.";
  }
  return "";
}
