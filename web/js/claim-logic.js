export const CLAIM_SHEET = "MTVN-Period expenses";
export const DEFAULT_ALLOWANCE = "120000";
export const DEFAULT_OVERNIGHT = "160000";
export const DEFAULT_PDF_DATE_FORMAT = "dd/mm/yyyy";
export const CLAIM_HISTORY_LIMIT = 10;
export const STAFF_PREFIX = "Nhân viên/ Staff name:  ";
export const ACCOUNT_PREFIX = "Số Tài khoản/Account Number: ";
export const BANK_PREFIX = "Ngân hàng/Bank Name: ";
export const BRANCH_PREFIX = "Chi nhánh/Branch: ";

export const PDF_DATE_FORMATS = [
  "dd/mm/yyyy", "mm/dd/yyyy", "yyyy/mm/dd", "dd-mm-yyyy", "mm-dd-yyyy",
  "yyyy-mm-dd", "dd.mm.yyyy", "mm.dd.yyyy", "yyyy.mm.dd", "dd-MMM-yyyy",
  "dd/MMM/yyyy", "dd MMM yyyy", "MMM-dd-yyyy", "MMM/dd/yyyy", "MMM dd, yyyy",
  "yyyy-MMM-dd", "dd-MMM-yy", "dd/mm/yy", "mm/dd/yy",
];

const EN_MONTHS = {
  jan: 1, feb: 2, mar: 3, apr: 4, may: 5, jun: 6,
  jul: 7, aug: 8, sep: 9, oct: 10, nov: 11, dec: 12,
};

export const SETTING_KEYS = [
  "LOCATION", "SOURCE_DIR", "OUTPUT_DIR", "REPORT_DIR", "WIN_USER", "ALLOWANCE", "OVERNIGHT",
  "SETUP_DONE", "STAFF_NAME", "STAFF_NAME_VI", "STAFF_NAME_EN",
  "EMP_CODE", "ACCOUNT", "BANK", "BRANCH", "PDF_DATE_FORMAT",
  "OT_REQUEST_BY", "OT_POSITION", "OT_DEPARTMENT", "OT_MANAGER",
  "OT_OUTPUT_DIR", "OT_TEMPLATE", "OT_WINDOW_START", "OT_WINDOW_END",
  "OT_HOLIDAYS", "OT_MAKEUP_WORK",
];

export function defaultSettings() {
  return {
    LOCATION: "",
    SOURCE_DIR: "",
    OUTPUT_DIR: "",
    REPORT_DIR: "",
    WIN_USER: "",
    ALLOWANCE: DEFAULT_ALLOWANCE,
    OVERNIGHT: DEFAULT_OVERNIGHT,
    SETUP_DONE: "",
    STAFF_NAME: "",
    STAFF_NAME_VI: "",
    STAFF_NAME_EN: "",
    EMP_CODE: "",
    ACCOUNT: "",
    BANK: "",
    BRANCH: "",
    PDF_DATE_FORMAT: DEFAULT_PDF_DATE_FORMAT,
    OT_REQUEST_BY: "Lại Hoàng Tuấn",
    OT_POSITION: "Service PI/T&L Leader",
    OT_DEPARTMENT: "Service PI/T&L",
    OT_MANAGER: "Peter Lam",
    OT_OUTPUT_DIR: "",
    OT_TEMPLATE: "",
    OT_WINDOW_START: "07:15",
    OT_WINDOW_END: "18:15",
    OT_HOLIDAYS: "01/01/2026;16/02/2026;17/02/2026;18/02/2026;19/02/2026;20/02/2026;27/04/2026;30/04/2026;01/05/2026;01/09/2026;02/09/2026",
    OT_MAKEUP_WORK: "",
  };
}

export function normalizeLogin(login) {
  return String(login || "").trim().toLowerCase();
}

export function loginEmail(login) {
  return normalizeLogin(login) + "@autoclaim.local";
}

// "." is not allowed in a database key.
export function loginPath(login) {
  return "autoclaim/logins/" + encodeURIComponent(normalizeLogin(login)).replace(/\./g, "%2E");
}

// Old accounts store only the uid. After a reset the login points to another sign-in email.
export function loginRecord(saved, login) {
  if (!saved) return null;
  if (typeof saved === "string") return { uid: saved, email: loginEmail(login), gone: false };
  return { uid: saved.uid || "", email: saved.email || loginEmail(login), gone: Boolean(saved.gone) };
}

export const ADMIN_LOGIN = "admin";
export const RESET_PASSWORD = "12345678";

export function newPasswordProblem(password, confirm) {
  if (String(password || "").length < 8) return "Mật khẩu tối thiểu 8 ký tự.";
  if (password === RESET_PASSWORD) return "Chọn mật khẩu khác " + RESET_PASSWORD + ".";
  if (password !== confirm) return "Hai ô mật khẩu khác nhau.";
  return "";
}

export function registerProblems(login, password, confirm) {
  const problems = [];
  if (!normalizeLogin(login)) problems.push("Nhập tên đăng nhập.");
  if (String(password || "").length < 8) problems.push("Mật khẩu tối thiểu 8 ký tự.");
  if (password !== confirm) problems.push("Hai ô mật khẩu khác nhau.");
  return problems;
}

export function parseSettingsText(content) {
  const conf = {};
  for (const line of String(content || "").split(/\r?\n/)) {
    if (!line.includes("=")) continue;
    const stripped = line.trim();
    if (!stripped || stripped.startsWith("#")) continue;
    const idx = line.indexOf("=");
    const key = line.slice(0, idx).trim();
    const value = line.slice(idx + 1);
    if (key) conf[key] = value;
  }
  return conf;
}

export function mergeSettings(base, updates) {
  return { ...defaultSettings(), ...(base || {}), ...(updates || {}) };
}

export function formatStaffName(vietnamese, english) {
  const vi = String(vietnamese || "").trim();
  const en = String(english || "").trim();
  if (vi && en) return vi + " (" + en + ")";
  return vi || en;
}

export function fieldsFromClaimTemplate(staffText, codeText, accountText, bankText, branchText) {
  const value = (text) => String(text || "").replace(/^[^:]*:/, "").trim();
  const staff = value(staffText);
  const match = /^(.*?)\s*\((.*)\)\s*$/.exec(staff);
  return {
    STAFF_NAME_VI: match ? match[1].trim() : staff,
    STAFF_NAME_EN: match ? match[2].trim() : "",
    EMP_CODE: String(codeText || "").trim(),
    ACCOUNT: value(accountText),
    BANK: value(bankText),
    BRANCH: value(branchText),
  };
}

export function personalFieldsComplete(settings) {
  return ["STAFF_NAME_VI", "STAFF_NAME_EN", "EMP_CODE", "ACCOUNT", "BANK", "BRANCH"]
    .every((key) => String(settings?.[key] || "").trim());
}

export function setupComplete(settings) {
  const conf = settings || {};
  if (String(conf.SETUP_DONE || "").trim() !== "1") return false;
  if (!normalizeLocation(conf.LOCATION)) return false;
  if (parseAllowance(conf.ALLOWANCE) == null) return false;
  if (parseAllowance(conf.OVERNIGHT) == null) return false;
  if (!personalFieldsComplete(conf)) return false;
  return true;
}

export function parseAllowance(text) {
  const raw = String(text == null ? "" : text).trim().replace(/ /g, "");
  if (/^\d+$/.test(raw)) {
    const number = Number(raw);
    return number > 0 ? number : null;
  }
  if (/^\d{1,3}([.,]\d{3})+$/.test(raw)) {
    const number = Number(raw.replace(/[.,]/g, ""));
    return number > 0 ? number : null;
  }
  return null;
}

export function formatMoney(value) {
  let digits = "";
  if (typeof value === "number" && Number.isInteger(value)) {
    digits = value > 0 ? String(value) : "";
  } else {
    digits = String(value == null ? "" : value).replace(/\D/g, "").replace(/^0+/, "");
  }
  if (!digits) return "";
  const parts = [];
  while (digits.length > 3) {
    parts.push(digits.slice(-3));
    digits = digits.slice(0, -3);
  }
  parts.push(digits);
  return parts.reverse().join(",");
}

export function parseClaimDate(text) {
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

export function formatClaimDate(date) {
  const d = String(date.getDate()).padStart(2, "0");
  const m = String(date.getMonth() + 1).padStart(2, "0");
  return d + "/" + m + "/" + date.getFullYear();
}

export function normalizePdfDateFormat(text) {
  const value = String(text || "").trim();
  return PDF_DATE_FORMATS.includes(value) ? value : DEFAULT_PDF_DATE_FORMAT;
}

export function englishMonthNumber(text) {
  return EN_MONTHS[String(text || "").trim().toLowerCase().slice(0, 3)] || null;
}

function datePatternRegex(pattern) {
  const tokens = String(pattern).match(/yyyy|MMM|yy|dd|mm|./g) || [];
  const parts = tokens.map((tok) => {
    if (tok === "yyyy") return "(?<yyyy>\\d{4})";
    if (tok === "yy") return "(?<yy>\\d{2})";
    if (tok === "MMM") return "(?<MMM>[A-Za-z]{3,9})";
    if (tok === "dd") return "(?<dd>\\d{1,2})";
    if (tok === "mm") return "(?<mm>\\d{1,2})";
    if (tok === " ") return "\\s+";
    if (tok === ",") return ",?\\s*";
    return tok.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  });
  return new RegExp(parts.join(""), "i");
}

export function parsePdfServiceDate(text, pattern) {
  const fmt = normalizePdfDateFormat(pattern);
  const raw = String(text || "").trim();
  if (!raw) return null;
  const match = datePatternRegex(fmt).exec(raw);
  if (!match || !match.groups) return null;
  try {
    let year = match.groups.yyyy ? Number(match.groups.yyyy) : Number(match.groups.yy);
    if (!match.groups.yyyy) year += year < 100 ? 2000 : 0;
    const month = match.groups.MMM ? englishMonthNumber(match.groups.MMM) : Number(match.groups.mm);
    const day = Number(match.groups.dd);
    if (!month) return null;
    const date = new Date(year, month - 1, day);
    if (date.getFullYear() !== year || date.getMonth() !== month - 1 || date.getDate() !== day) return null;
    return date;
  } catch {
    return null;
  }
}

export function serviceDateSnippet(text) {
  const match = /Service Date\s*:\s*(.+)/i.exec(text || "");
  if (!match) return "";
  return match[1].split(/\s+/).join(" ").trim();
}

export function normalizeLocation(text) {
  const value = String(text || "").trim().toUpperCase();
  return value === "HCM" || value === "HN" ? value : "";
}

export function modesForScope(scope, location) {
  let next = String(scope || "3").trim() || "3";
  if (!["1", "2", "3"].includes(next)) next = "3";
  const modes = {};
  if (next === "1") modes[location] = { is_main_target: true };
  else if (next === "2") modes.TINH = { is_main_target: false };
  else {
    modes[location] = { is_main_target: true };
    modes.TINH = { is_main_target: false };
  }
  return [next, modes];
}

export function isCandidatePdf(name) {
  const base = String(name || "");
  return base.toLowerCase().endsWith(".pdf")
    && !base.startsWith("VT")
    && !base.toLowerCase().includes("coverpage");
}

export function scanCutoffDate(scope, location, cityDate, provinceDate) {
  const next = String(scope || "3").trim() || "3";
  const dates = [];
  if (next === "1" || next === "3") {
    const city = parseClaimDate(cityDate);
    if (city) dates.push(dayOnly(city));
  }
  if (next === "2" || next === "3") {
    const province = parseClaimDate(provinceDate);
    if (province) dates.push(dayOnly(province));
  }
  if (!dates.length) return null;
  return dates.reduce((earliest, date) => (date < earliest ? date : earliest));
}

export function shouldReadClaimPdf(fileDate, cutoffDate) {
  if (!cutoffDate || !fileDate) return false;
  const created = dayOnly(fileDate instanceof Date ? fileDate : new Date(fileDate));
  if (Number.isNaN(created.getTime())) return false;
  return created > dayOnly(cutoffDate);
}

export function csaRelativePath(file) {
  const parts = String(file.webkitRelativePath || file.name).split("/").filter(Boolean);
  return parts.length > 1 ? parts.slice(1).join("/") : parts[0];
}

export function csaFilesToScan(files, cutoffDate) {
  return (files || []).filter((file) => isCandidatePdf(file.name) && shouldReadClaimPdf(file.lastModified, cutoffDate));
}

export function serviceDateRecord(pdf, location, dateFormat) {
  const date = extractPdfDataFromText(pdf.text, pdf.name, location, dateFormat).data?.date;
  return parseClaimDate(date) ? { modified: pdf.created.getTime(), format: dateFormat, date } : null;
}

export function knownOldReport(item, record, cutoffDate, dateFormat) {
  if (!record || record.modified !== item.created.getTime() || record.format !== dateFormat) return false;
  const service = parseClaimDate(record.date);
  return Boolean(service) && dayOnly(service) <= dayOnly(cutoffDate);
}

export function makeSkip(date, short, details, log) {
  const cleanDate = String(date || "").trim();
  const cleanShort = String(short || "").trim();
  const cleanDetails = (details || []).map((line) => String(line)).filter((line) => line.trim());
  return {
    date: cleanDate,
    short: cleanShort,
    details: cleanDetails,
    log: log || (cleanDate ? cleanDate + " - " + cleanShort : cleanShort),
  };
}

export function textFromPdfItems(items) {
  const rows = [];
  for (const item of items || []) {
    const str = String(item?.str || "");
    if (!str) continue;
    const x = Number(item.transform?.[4] || 0);
    const y = Number(item.transform?.[5] || 0);
    let row = rows.find((entry) => Math.abs(entry.y - y) <= 3);
    if (!row) {
      row = { y, parts: [] };
      rows.push(row);
    }
    row.parts.push({ x, str });
  }
  rows.sort((a, b) => b.y - a.y);
  return rows.map((row) => row.parts.sort((a, b) => a.x - b.x).map((part) => part.str).join("").replace(/\s+/g, " ").trim()).filter(Boolean).join("\n");
}

export function sortClaimRows(rows) {
  const list = [...(rows || [])];
  const scanned = list.filter((row) => !row.manual).sort((a, b) => (parseClaimDate(a.date) || 0) - (parseClaimDate(b.date) || 0));
  const extras = list.filter((row) => row.manual);
  return [...scanned, ...extras];
}

export function pdfCompanyFromLines(lines) {
  for (const line of lines || []) {
    if (line.includes("Company:") || line.includes("Company :")) {
      const name = line.split(":").slice(1).join(":").trim();
      return name || "N/A";
    }
  }
  return "N/A";
}

export function displayDateFromSnippet(snippet) {
  const raw = String(snippet || "").trim();
  const match = raw.match(/\d{1,2}[./-]\d{1,2}[./-]\d{2,4}|\d{1,2}[./-][A-Za-z]{3}[./-]\d{2,4}|[A-Za-z]{3}\s+\d{1,2},?\s+\d{4}/);
  return match ? match[0] : "";
}

export function extractPdfDataFromText(rawText, fileName, configLocation, dateFormat) {
  const text = String(rawText || "");
  const lines = text.split("\n");
  const clean = text.split(/\s+/).join(" ");
  const company = pdfCompanyFromLines(lines);
  if (!clean.includes("METTLER TOLEDO")) {
    return {
      data: null,
      skip: makeSkip("", "Không phải CSA", ["bỏ qua: " + (company !== "N/A" ? company : fileName)], "Bỏ qua " + fileName + ": không phải report Mettler Toledo."),
    };
  }
  const snippet = serviceDateSnippet(clean);
  const parsed = snippet ? parsePdfServiceDate(snippet, dateFormat) : null;
  if (!parsed) {
    const shown = snippet ? (snippet.length > 80 ? snippet.slice(0, 80) + "…" : snippet) : "(không thấy Service Date)";
    return {
      data: null,
      skip: makeSkip(
        displayDateFromSnippet(snippet),
        "Sai format",
        ["bỏ qua: " + (company !== "N/A" ? company : fileName), "sai format: " + shown],
        "Bỏ qua " + fileName + ": sai format theo định dạng " + normalizePdfDateFormat(dateFormat) + ".",
      ),
    };
  }
  let stateVal = "";
  const stateMatch = /State\/Province\s*[:]\s*(.*?)(?=\s{2,}|\n|$)/.exec(text);
  if (stateMatch) {
    let temp = stateMatch[1].trim();
    const pos = temp.toUpperCase().indexOf("PHONE");
    stateVal = (pos !== -1 ? temp.slice(0, pos) : temp).replace(/[:\-_.\s\t]+$/, "").trim();
  }
  let isMain = false;
  if (configLocation === "HCM" && stateVal.includes("Ho Chi Minh City")) isMain = true;
  if (configLocation === "HN" && stateVal.includes("Ha Noi")) isMain = true;
  return {
    data: {
      date: formatClaimDate(parsed),
      company,
      is_main: isMain,
      state: stateVal,
    },
    skip: null,
  };
}

function dayOnly(date) {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate());
}

export function collectRows(pdfFiles, location, modes, dateFormat) {
  const finalStorage = {};
  for (const tag of Object.keys(modes)) finalStorage[tag] = {};
  const logs = [];
  const skips = [];
  for (const pdf of pdfFiles) {
    const parsed = extractPdfDataFromText(pdf.text, pdf.name, location, dateFormat);
    if (parsed.skip) {
      logs.push(parsed.skip.log);
      skips.push(parsed.skip);
      continue;
    }
    const item = {
      name: pdf.name,
      path: pdf.path || pdf.name,
      bytes: pdf.bytes,
      date: parsed.data.date,
      company: parsed.data.company,
      is_main: parsed.data.is_main,
      state: parsed.data.state,
    };
    const created = dayOnly(pdf.created instanceof Date ? pdf.created : new Date(pdf.created));
    for (const [tag, meta] of Object.entries(modes)) {
      if (item.is_main !== meta.is_main_target) continue;
      const lastDay = dayOnly(meta.last_date);
      if (created <= lastDay) continue;
      const serviceDay = parseClaimDate(item.date);
      if (!serviceDay || dayOnly(serviceDay) <= lastDay) {
        const skip = makeSkip(
          item.date,
          "Ngày cũ",
          [
            "bỏ qua: " + (item.company !== "N/A" ? item.company : pdf.name),
            "ngày cũ: " + (item.date || "(không đọc được)"),
            "ngày claim cuối: " + formatClaimDate(lastDay),
          ],
          "Bỏ qua " + pdf.name + ": ngày cũ " + (item.date || "?") + ", không sau ngày claim cuối " + formatClaimDate(lastDay) + ".",
        );
        logs.push(skip.log);
        skips.push(skip);
        continue;
      }
      if (finalStorage[tag][item.date]) {
        const kept = finalStorage[tag][item.date];
        let dropped;
        let taken;
        if (!item.is_main) {
          dropped = kept;
          taken = item;
          finalStorage[tag][item.date] = item;
        } else {
          dropped = item;
          taken = kept;
        }
        const skip = makeSkip(
          item.date,
          "Trùng ngày",
          [
            "bỏ qua: " + (dropped.company || dropped.name),
            "lấy: " + (taken.company || taken.name),
          ],
          "Bỏ qua " + dropped.name + ": trùng ngày " + item.date + ". Ưu tiên lấy CSA của tỉnh (" + taken.name + ").",
        );
        logs.push(skip.log);
        skips.push(skip);
      } else {
        finalStorage[tag][item.date] = item;
        logs.push("Khớp [" + tag + "]: " + item.date + " - " + item.company);
      }
    }
  }
  return { grouped: finalStorage, logs, skips };
}

export function previewGroups(pdfFiles, location, modes, dateFormat) {
  const { grouped, logs, skips } = collectRows(pdfFiles, location, modes, dateFormat);
  const groups = {};
  for (const [tag, meta] of Object.entries(modes)) {
    groups[tag] = {
      rows: sortClaimRows(Object.values(grouped[tag] || {})),
      is_tinh: !meta.is_main_target,
    };
  }
  return { groups, logs, skips };
}

export const MANUAL_COST_TYPES = [
  { id: "hotel", label: "phí khách sạn", column: 6 },
  { id: "entertain", label: "chi phí tiếp khách", column: 5 },
  { id: "transport", label: "vé xe/tàu", column: 7 },
  { id: "other", label: "chi phí khác", column: 9 },
];

export function manualCostType(id) {
  return MANUAL_COST_TYPES.find((item) => item.id === id) || null;
}

export function manualInvoiceText(noInvoice, invoice) {
  return noInvoice ? "" : String(invoice || "").trim();
}

export function manualTypeIdFromAmounts(amounts) {
  const column = Number(Object.keys(amounts || {})[0]);
  const found = MANUAL_COST_TYPES.find((item) => item.column === column);
  return found ? found.id : "hotel";
}

export function manualRowEmpty(input) {
  return !parseClaimDate(input?.date)
    && !String(input?.description || "").trim()
    && !String(input?.invoice || "").trim()
    && !input?.amount
    && !input?.noInvoice;
}

export function manualRowProblems(input) {
  const problems = [];
  if (!parseClaimDate(input?.date)) problems.push("Nhập ngày.");
  if (!String(input?.description || "").trim()) problems.push("Nhập nội dung.");
  if (!manualCostType(input?.typeId)) problems.push("Chọn loại chi phí.");
  if (!input?.amount) problems.push("Nhập số tiền.");
  if (!input?.noInvoice && !String(input?.invoice || "").trim()) problems.push("Nhập số hóa đơn hoặc tích Không có hóa đơn.");
  return problems;
}

export function manualAmountTotal(row) {
  let total = 0;
  for (const value of Object.values(row?.amounts || {})) total += Number(value) || 0;
  return total;
}

const FILE_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export function claimFileStamp(date = new Date()) {
  return String(date.getFullYear()) + FILE_MONTHS[date.getMonth()] + String(date.getDate()).padStart(2, "0");
}

export function claimExcelName(tag, date = new Date()) {
  return "Claim_Summary_" + tag + "_" + claimFileStamp(date) + ".xlsx";
}

export function claimPdfName(tag, date = new Date()) {
  return "Report_" + tag + "_" + claimFileStamp(date) + ".pdf";
}

export function folderLeafName(path) {
  const clean = String(path || "").trim().replace(/[\\/]+$/, "");
  const parts = clean.split(/[\\/]/).filter(Boolean);
  return parts[parts.length - 1] || "";
}

export function parentFolderPath(path) {
  const clean = String(path || "").trim().replace(/[\\/]+$/, "");
  const cut = Math.max(clean.lastIndexOf("\\"), clean.lastIndexOf("/"));
  return cut > 0 ? clean.slice(0, cut) : "";
}

export const DEFAULT_JOB_PATH = "D:\\Documents\\Claim\\Job";

export function jobPathFromOutput(path) {
  return String(path || "").trim().replace(/[\\/]+$/, "");
}

export function looksLikeClaimFolder(folderName, childNames) {
  const name = String(folderName || "").trim().toLowerCase();
  const names = childNames || [];
  return name === "claim_form" || names.includes("HCM") || names.includes("TINH");
}

export function reportSavePath(savePath) {
  const root = String(savePath || "").trim().replace(/[\\/]+$/, "");
  if (!root) return "";
  if (folderLeafName(root).toLowerCase() === "claim_form") return root;
  return root + "\\Claim_form";
}

export function otSavePath(savePath) {
  const root = String(savePath || "").trim().replace(/[\\/]+$/, "");
  return root ? root + "\\OT" : "";
}

export function relativeParts(rootPath, path) {
  const split = (text) => String(text || "").trim().split(/[\\/]+/).filter(Boolean);
  const root = split(rootPath);
  const parts = split(path);
  if (!root.length || parts.length < root.length) return null;
  if (root.some((part, index) => part.toLowerCase() !== parts[index].toLowerCase())) return null;
  const rest = parts.slice(root.length);
  return rest.some((part) => /^\.+$/.test(part) || /[<>:"|?*]/.test(part)) ? null : rest;
}

export function rebasePath(oldRoot, newRoot, path) {
  const parts = relativeParts(oldRoot, path);
  return parts ? [jobPathFromOutput(newRoot), ...parts].join("\\") : path;
}

export function savePaths(settings, reportIsRoot = false) {
  const root = jobPathFromOutput(settings?.OUTPUT_DIR);
  if (!root) return null;
  const inside = (path, fallback) => (relativeParts(root, path) ? jobPathFromOutput(path) : fallback);
  return {
    root,
    report: inside(settings.REPORT_DIR, reportIsRoot ? root : reportSavePath(root)),
    ot: inside(settings.OT_OUTPUT_DIR, otSavePath(root)),
  };
}

export function savePathProblem(root, report, ot) {
  for (const [label, path] of [["Đường dẫn chứa report", report], ["Đường dẫn chứa OT", ot]]) {
    if (!relativeParts(root, path)) return label + " phải nằm trong " + root + ".";
  }
  return "";
}

export function fallbackClaimDate(today = new Date()) {
  const back = today.getDate() < 5 ? 1 : 0;
  return new Date(today.getFullYear(), today.getMonth() - back, 1);
}

export function csaSourcePath(winUser) {
  const user = String(winUser || "").trim();
  if (!user) return "";
  return "C:\\Users\\" + user + "\\AppData\\Roaming\\Mettler Toledo\\DSM\\GeneratedDocuments\\ServiceAssignments";
}

export function isCsaDestPath(path) {
  const leaf = folderLeafName(path).toLowerCase();
  return leaf === "csa" || leaf === "csa_sync";
}

export function backupFolderName(folderName, stamp, existingNames) {
  const base = String(folderName || "") + "_backup" + String(stamp || "");
  const used = new Set(existingNames || []);
  if (!used.has(base)) return base;
  let index = 2;
  while (used.has(base + "_" + index)) index += 1;
  return base + "_" + index;
}

export function csaLinkPath(claimFolderPath) {
  const parent = parentFolderPath(claimFolderPath);
  return parent ? parent + "\\CSA" : "";
}

export function csaLinkBat(claimFolderPath, sourcePath) {
  const link = csaLinkPath(claimFolderPath);
  const source = String(sourcePath || "").trim().replace(/[\\/]+$/, "");
  if (!link || !source) return "";
  return [
    "@echo off",
    "if exist \"" + link + "\" (",
    "  echo Lien ket CSA da co.",
    ") else (",
    "  mklink /J \"" + link + "\" \"" + source + "\"",
    ")",
    "pause",
    "",
  ].join("\r\n");
}

export function previewRowsForTag(groups, manuals, tag) {
  const scanned = sortClaimRows((groups?.[tag]?.rows || []).filter((row) => !row.manual));
  const extras = (manuals || []).filter((row) => row.tag === tag);
  return [...scanned, ...extras];
}

export function rowsForExport(groups, manualRows) {
  const merged = {};
  for (const [tag, meta] of Object.entries(groups || {})) {
    merged[tag] = { rows: [...meta.rows].filter((row) => !row.manual), is_tinh: meta.is_tinh };
  }
  for (const manual of manualRows || []) {
    const tag = manual.tag;
    if (!merged[tag]) merged[tag] = { rows: [], is_tinh: tag === "TINH" };
    merged[tag].rows.push(manual);
  }
  return merged;
}

export function chooseSaveMode(canWriteFolder) {
  return canWriteFolder ? "folder" : "download";
}

export function claimHistoryLabel(rows, manual) {
  const dates = [];
  for (const row of [...(rows || []), ...(manual || [])]) {
    const parsed = parseClaimDate(row.date);
    if (parsed && !dates.some((item) => item.getTime() === parsed.getTime())) dates.push(parsed);
  }
  dates.sort((a, b) => a - b);
  const count = (rows || []).length + (manual || []).length;
  if (!dates.length) return "Claim · " + count + " dòng";
  let span = formatClaimDate(dates[0]);
  if (dates.length > 1) span += " – " + formatClaimDate(dates[dates.length - 1]);
  return span + " · " + count + " dòng";
}

export function rememberClaimExport(items, payload, savedAt) {
  const rows = [...(payload.rows || [])];
  const manual = [...(payload.manual || [])];
  const entry = {
    saved_at: savedAt,
    label: claimHistoryLabel(rows, manual),
    scope: payload.scope || "",
    city_date: payload.city_date || "",
    province_date: payload.province_date || "",
    location: payload.location || "",
    rows,
    manual,
    attachments: [...(payload.attachments || [])],
  };
  return [entry, ...(items || [])].slice(0, CLAIM_HISTORY_LIMIT);
}

export function fieldProblems(settings, scope, cityDate, provinceDate) {
  const problems = new Set();
  if (!normalizeLocation(settings.LOCATION)) problems.add("location");
  if (parseAllowance(settings.ALLOWANCE) == null) problems.add("allowance");
  if (parseAllowance(settings.OVERNIGHT) == null) problems.add("overnight");
  const next = String(scope || "3");
  if ((next === "1" || next === "3") && !parseClaimDate(cityDate)) problems.add("city_date");
  if ((next === "2" || next === "3") && !parseClaimDate(provinceDate)) problems.add("province_date");
  return problems;
}

export function todayStamp(date = new Date()) {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return "" + y + m + d;
}

export function minuteStamp(date = new Date()) {
  return todayStamp(date) + String(date.getHours()).padStart(2, "0") + String(date.getMinutes()).padStart(2, "0");
}

export function newerFolderNames(folderNames, lastDate) {
  if (!lastDate) return [];
  return (folderNames || [])
    .filter((name) => /^\d{8}$/.test(name))
    .filter((name) => {
      const date = new Date(Number(name.slice(0, 4)), Number(name.slice(4, 6)) - 1, Number(name.slice(6, 8)));
      return date > lastDate;
    })
    .sort();
}
