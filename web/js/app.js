import {
  defaultSettings, mergeSettings, parseSettingsText, setupComplete, normalizeLocation,
  parseAllowance, formatMoney, parseClaimDate, formatClaimDate, modesForScope,
  isCandidatePdf, scanCutoffDate, shouldReadClaimPdf, previewGroups, rowsForExport, sortClaimRows, chooseSaveMode, rememberClaimExport,
  manualAmountTotal, previewRowsForTag, MANUAL_COST_TYPES, manualCostType,
  manualInvoiceText, manualRowEmpty, manualRowProblems, manualTypeIdFromAmounts, claimExcelName, claimPdfName,
  folderLeafName, jobPathFromOutput, backupFolderName, fieldsFromClaimTemplate,
  looksLikeClaimFolder, csaSourcePath, isCsaDestPath,
  csaRelativePath, csaFilesToScan, serviceDateRecord, knownOldReport, relativeParts, rebasePath, savePaths, savePathProblem, fallbackClaimDate,
  ADMIN_LOGIN, RESET_PASSWORD, fieldProblems, todayStamp, minuteStamp, newerFolderNames, PDF_DATE_FORMATS,
} from "./claim-logic.js";
import {
  parseDate, parseClock, combine, calculate, batchFiles, buildReason, clockIssue, tidyClock,
  TIME_CHOICES, BREAK_CHOICES, parseDateList, endDateForCount, spanDayCount,
  rememberOtExport, formatDate, DEFAULT_BREAK, dateKey,
  holidayColumns, addHoliday, removeHoliday, holidayChip,
} from "./ot-logic.js";
import {
  expectedDateIssue, jobDueAmount, otFileHours, makeJobItem, makeOtItem,
  applyJobReceipt, applyOtReceipt, jobReceived, jobWaiting, otReceivedHours, otWaitingHours,
  needsMore, isOverdue, waitingTotals, viewItems, closeNote, REASONS,
} from "./track-logic.js";
import { watchAuth, registerAccount, loginAccount, logoutAccount, restoredSession, hasRememberedLogin, accountStatus, replaceResetPassword } from "./auth.js";
import { listAccounts, resetAccount, deleteAccount } from "./admin.js";
import { loadAccountData, saveSettings, saveClaimHistory, saveOtHistory, clearTemplate, readTracking, saveTracking, saveProfile, permissionDenied, warmDatabase } from "./store.js";
import {
  supportsFolders, isPhone, pickFolder, pickFiles, browseFolder, rememberFolder, readServiceDates, rememberServiceDates, restoreFolder, getNestedDirectory, ensurePermission,
  findClaimDates, getDirectory, writeFile, fileExists, downloadBytes, listChildNames, readSavedFile,
  forgetFolder, directoryExists, backupDirectory,
} from "./folders.js";
import { extractPdfText, buildReportPdf } from "./claim-pdf.js";
import { fillClaimWorkbook, CLAIM_ROW_LIMIT, workbookHasClaimSheet, claimAmountColumns, claimSheetValue } from "./claim-xlsx.js";
import { fillOtDocx, otTemplateIssue, readOtTemplateFields } from "./ot-docx.js";
import { convertDocxToPdf, pdfLooksValid } from "./ot-pdf.js";

const state = {
  user: null,
  login: "",
  display: "",
  settings: defaultSettings(),
  settingsDirty: false,
  claimHistory: [],
  otHistory: [],
  tracking: [],
  trackingError: "",
  popupDone: null,
  folders: { job: null, claim: null, ot: null },
  csaFiles: [],
  csaFresh: false,
  preview: null,
  manuals: [],
  claimBusy: false,
  otBusy: false,
  claimFiles: [],
  otFiles: [],
  attachments: [],
  otForms: [emptyOtForm()],
  authMode: "login",
};

const $ = (id) => document.getElementById(id);

function emptyOtForm() {
  return {
    start_date: "", start_time: "07:30", end_date: "", end_time: "17:30",
    job: "", customer: "", wo: "", break_time: DEFAULT_BREAK,
    span_mode: "same", day_count: "1", holiday_flags: {}, overnight_mode: "",
  };
}

function showPopup(title, html) {
  $("popup-title").textContent = title;
  $("popup-body").innerHTML = html;
  $("popup").classList.remove("hidden");
}

function hidePopup() {
  $("popup").classList.add("hidden");
  $("popup").querySelector(".popup").classList.remove("popup-wide");
  if (state.popupDone) {
    const done = state.popupDone;
    state.popupDone = null;
    done();
  }
}

function todayText() {
  const now = new Date();
  return formatClaimDate(now);
}

function exportedDay(iso) {
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? "" : formatClaimDate(date);
}

function askExpectedDate() {
  return new Promise((resolve) => {
    showPopup("Ngày dự kiến nhận", `
      <div class="stack">
        <label class="field">Ngày dự kiến nhận <input id="track-date" class="w-date" type="date"></label>
        <p id="track-date-error" class="skip"></p>
        <button id="track-date-ok" class="btn-run" type="button">Tiếp tục xuất</button>
      </div>`);
    state.popupDone = () => resolve(null);
    $("track-date-ok").onclick = () => {
      const value = readDateValue("track-date");
      const issue = expectedDateIssue(value);
      if (issue) {
        $("track-date-error").textContent = issue;
        return;
      }
      state.popupDone = null;
      hidePopup();
      resolve(value);
    };
  });
}

// The phone and the computer share this list, so change the saved copy, not the one loaded earlier.
async function persistTracking(change) {
  try {
    const next = change(await readTracking(state.user.uid));
    await saveTracking(state.user.uid, next);
    state.tracking = next;
    return true;
  } catch {
    return false;
  }
}

async function refreshTracking() {
  const user = state.user;
  if (!user || $("track-tab").classList.contains("hidden")) return;
  const items = await readTracking(user.uid).catch(() => null);
  if (!items || state.user !== user) return;
  state.tracking = items;
  renderTracking();
}

function logClaim(text) {
  $("claim-log").textContent = text;
}

function setStatus(id, text, kind) {
  const el = $(id);
  el.textContent = text;
  el.classList.remove("busy", "ok", "bad");
  if (kind) el.classList.add(kind);
  setProcessing(id, kind === "busy" ? text : "");
}

const processingTexts = new Map();

function setProcessing(key, text) {
  processingTexts.delete(key);
  if (text) processingTexts.set(key, text);
  $("processing").classList.toggle("hidden", !processingTexts.size);
  $("processing-text").textContent = [...processingTexts.values()].pop() || "";
}

async function withProcessing(text, work) {
  const key = Symbol(text);
  setProcessing(key, text);
  try {
    await paintSoon();
    return await work();
  } finally {
    setProcessing(key, "");
  }
}

function setClaimBusy(busy) {
  state.claimBusy = busy;
  $("btn-run").disabled = busy;
  $("btn-export").disabled = busy || !state.preview;
}

function setOtBusy(busy) {
  state.otBusy = busy;
  $("btn-ot-preview").disabled = busy;
  $("btn-ot-export").disabled = busy;
  $("btn-ot-print").disabled = busy;
}

function paintSoon() {
  // The timer keeps work going in a background tab, where animation frames stop.
  return new Promise((resolve) => {
    requestAnimationFrame(() => setTimeout(resolve));
    setTimeout(resolve, 200);
  });
}

function fileUrl(bytes, mime) {
  return URL.createObjectURL(new Blob([bytes], { type: mime }));
}

function viewPdf(bytes) {
  window.open(fileUrl(bytes, "application/pdf"), "_blank");
}

function printPdf(bytes) {
  const frame = document.createElement("iframe");
  frame.style.display = "none";
  frame.src = fileUrl(bytes, "application/pdf");
  document.body.appendChild(frame);
  frame.onload = () => frame.contentWindow.print();
}

async function savedBytesFor(file) {
  if (!file.saved) return file.bytes;
  const allowed = await ensurePermission(file.root, false);
  if (!allowed) throw new Error("Chưa đọc được file trong thư mục.");
  try {
    return await readSavedFile(file.root, file.parts, file.name);
  } catch (error) {
    if (error && error.message === "Chưa đọc được file trong thư mục.") throw error;
    throw new Error("Không thấy file.");
  }
}

function openFile(name, bytes) {
  if (name.toLowerCase().endsWith(".pdf")) viewPdf(bytes);
  else downloadBytes(name, bytes);
}

async function openResultFolder(file) {
  if (!(await ensurePermission(file.root, false))) throw new Error("Chưa đọc được thư mục.");
  const picked = await browseFolder(file.root, file.parts);
  if (picked) openFile(picked.name, new Uint8Array(await picked.arrayBuffer()));
}

function renderResult(boxId, files) {
  const box = $(boxId);
  if (!files.length) {
    box.classList.add("hidden");
    box.innerHTML = "";
    return;
  }
  box.classList.remove("hidden");
  box.innerHTML = "<h3>Kết quả xuất</h3><div class='result-grid'>" + files.map((file, index) => {
    const pdf = file.mime === "application/pdf";
    const path = file.saved && file.path ? file.path : file.name;
    return "<span class='result-name'>" + escapeHtml(path) + "</span><div class='row'>"
      + ((pdf || file.saved) ? "<button type='button' class='btn-accent' data-view='" + index + "'>Xem</button>" : "")
      + (pdf ? "<button type='button' class='btn-open' data-print='" + index + "'>In</button>" : "")
      + (file.saved ? "<button type='button' class='btn-help' data-folder='" + index + "'>Mở thư mục</button>" : "")
      + (file.saved ? "" : "<button type='button' class='btn-run' data-save='" + index + "'>Tải</button>")
      + "</div>";
  }).join("") + "</div><p><button type='button' class='btn-accent' data-close-result>Đóng kết quả</button></p>";
  box.querySelectorAll("[data-view]").forEach((button) => {
    button.onclick = async () => {
      const file = files[Number(button.dataset.view)];
      try {
        const bytes = await withProcessing("Đang mở " + file.name + "...", () => savedBytesFor(file));
        if (file.mime === "application/pdf") viewPdf(bytes);
        else downloadBytes(file.name, bytes, file.mime);
      } catch (error) {
        alert(error.message || "Chưa đọc được file trong thư mục.");
      }
    };
  });
  box.querySelectorAll("[data-print]").forEach((button) => {
    button.onclick = async () => {
      try {
        printPdf(await withProcessing("Đang chuẩn bị in...", () => savedBytesFor(files[Number(button.dataset.print)])));
      } catch (error) {
        alert(error.message || "Chưa đọc được file trong thư mục.");
      }
    };
  });
  box.querySelectorAll("[data-folder]").forEach((button) => {
    button.onclick = async () => {
      try {
        await openResultFolder(files[Number(button.dataset.folder)]);
      } catch {
        alert("Không mở được thư mục. Kiểm tra thư mục còn trên máy không.");
      }
    };
  });
  box.querySelectorAll("[data-save]").forEach((button) => {
    button.onclick = () => {
      const file = files[Number(button.dataset.save)];
      downloadBytes(file.name, file.bytes, file.mime);
    };
  });
  box.querySelector("[data-close-result]").onclick = () => {
    box.classList.add("hidden");
  };
}

async function fetchBytes(path) {
  const res = await fetch(path);
  if (!res.ok) throw new Error("Không tải được " + path);
  return new Uint8Array(await res.arrayBuffer());
}

function toIsoDate(text) {
  const date = parseClaimDate(text);
  if (!date) return "";
  return date.getFullYear() + "-" + String(date.getMonth() + 1).padStart(2, "0") + "-" + String(date.getDate()).padStart(2, "0");
}

function fromIsoDate(text) {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(text || "").trim());
  return match ? match[3] + "/" + match[2] + "/" + match[1] : "";
}

function readDateValue(id) {
  const input = $(id);
  return input.type === "date" ? fromIsoDate(input.value) : input.value.trim();
}

function writeDateValue(id, text) {
  const input = $(id);
  input.value = input.type === "date" ? toIsoDate(text) : text;
}

function savedCsaPath() {
  const saved = String(state.settings.SOURCE_DIR || "").trim();
  if (saved && !isCsaDestPath(saved)) return saved;
  return csaSourcePath(state.settings.WIN_USER);
}

function savedJobPath() {
  return jobPathFromOutput(state.settings.OUTPUT_DIR);
}

function jobReady() {
  return Boolean(state.folders.job);
}

async function bindJob(handle, create, write = true, settings = state.settings) {
  state.folders.job = handle;
  state.folders.claim = null;
  state.folders.ot = null;
  if (!handle) return false;
  let paths;
  try {
    if (!(await ensurePermission(handle, write))) return false;
    const names = await listChildNames(handle);
    paths = savePaths({ ...settings, OUTPUT_DIR: settings.OUTPUT_DIR || handle.name }, looksLikeClaimFolder(handle.name, names));
    state.folders.claim = await getNestedDirectory(handle, relativeParts(paths.root, paths.report), create);
  } catch {
    return false;
  }
  try {
    state.folders.ot = await getNestedDirectory(handle, relativeParts(paths.root, paths.ot), create);
  } catch {
    state.folders.ot = null;
  }
  return true;
}

async function readyClaimFolder() {
  const job = state.folders.job || await restoreFolder("job");
  await bindJob(job, false, false);
  return state.folders.claim;
}

async function saveCsaPath(path) {
  const next = { ...state.settings, SOURCE_DIR: path };
  await saveSettings(state.user.uid, next);
  state.settings = next;
  paintFolderStatus();
}

function bindMoneyInput(input, onParsed) {
  if (!input) return;
  input.addEventListener("input", () => {
    const digitsBefore = input.value.slice(0, input.selectionStart || 0).replace(/\D/g, "").length;
    const formatted = formatMoney(input.value);
    input.value = formatted;
    let seen = 0;
    let pos = digitsBefore === 0 ? 0 : formatted.length;
    for (let i = 0; i < formatted.length; i += 1) {
      if (/\d/.test(formatted[i])) seen += 1;
      if (seen >= digitsBefore && digitsBefore > 0) {
        pos = i + 1;
        break;
      }
    }
    input.setSelectionRange(pos, pos);
    if (onParsed) onParsed(parseAllowance(formatted));
  });
}

function escapeHtml(text) {
  return String(text || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");
}

function paintFolderStatus() {
  const paths = savePaths(state.settings);
  $("folder-status").textContent = [
    "CSA gốc: " + (savedCsaPath() || "chưa chọn"),
    "Lưu report: " + (paths?.report || "chưa chọn"),
    "Lưu OT: " + (paths?.ot || "chưa chọn"),
  ].join(" · ");
}

function currentScope() {
  return document.querySelector("input[name=scope]:checked").value;
}

function sideLocked(tag) {
  const scope = currentScope();
  if (scope === "1") return tag === "TINH";
  if (scope === "2") return tag !== "TINH";
  return false;
}

function applyScopeLock() {
  const cityLocked = currentScope() === "2";
  const tinhLocked = currentScope() === "1";
  $("city-date").disabled = cityLocked;
  $("province-date").disabled = tinhLocked;
  $("city-date-label").classList.toggle("locked", cityLocked);
  $("province-date-label").classList.toggle("locked", tinhLocked);
  $("city-panel").classList.toggle("locked", cityLocked);
  $("tinh-panel").classList.toggle("locked", tinhLocked);
  renderPreview();
}

function renderPreview() {
  const groups = state.preview?.groups || {};
  const location = normalizeLocation(state.settings.LOCATION) || "HCM";
  $("city-title").textContent = "Nội thành " + location;
  fillPreviewTable("city-rows", previewRowsForTag(groups, state.manuals, location), location);
  fillPreviewTable("tinh-rows", previewRowsForTag(groups, state.manuals, "TINH"), "TINH");
  $("btn-export").disabled = state.claimBusy || !state.preview;
}

function fillPreviewTable(id, rows, tag) {
  const body = $(id);
  body.innerHTML = "";
  rows.forEach((row, index) => {
    const tr = document.createElement("tr");
    const allowance = row.manual ? formatMoney(manualAmountTotal(row)) : (row.company === "N/A" ? "" : formatMoney(row.allowance ?? parseAllowance(state.settings.ALLOWANCE)));
    tr.innerHTML = "<td>" + (row.date || "") + "</td><td>" + (row.manual ? (row.description || "") : (tag === "TINH" ? (row.company + " - " + row.state) : row.company)) + "</td><td></td><td></td>";
    const money = document.createElement("input");
    money.className = "w-money";
    money.value = allowance;
    money.disabled = sideLocked(tag) || Boolean(row.manual) || row.company === "N/A";
    bindMoneyInput(money, (parsed) => {
      if (parsed) row.allowance = parsed;
    });
    tr.children[2].appendChild(money);
    if (!row.manual) {
      const night = document.createElement("label");
      night.innerHTML = "<input type='checkbox'> Qua đêm";
      night.querySelector("input").checked = Boolean(row.overnight);
      night.querySelector("input").disabled = sideLocked(tag);
      night.querySelector("input").addEventListener("change", (event) => {
        row.overnight = event.target.checked;
        row.allowance = event.target.checked ? parseAllowance(state.settings.OVERNIGHT) : parseAllowance(state.settings.ALLOWANCE);
        renderPreview();
      });
      tr.children[2].appendChild(night);
    }
    const del = document.createElement("button");
    del.type = "button";
    del.className = "btn-danger";
    del.textContent = "−";
    del.disabled = sideLocked(tag);
    del.addEventListener("click", () => {
      if (row.manual) state.manuals = state.manuals.filter((item) => item !== row);
      else {
        const group = state.preview?.groups?.[tag];
        if (group) group.rows = group.rows.filter((item) => item !== row);
      }
      renderPreview();
    });
    tr.children[3].appendChild(del);
    body.appendChild(tr);
  });
}

function askCsaFiles() {
  return new Promise((resolve) => {
    const reuse = state.csaFiles.length
      ? `<button id="csa-reuse" class="btn-accent" type="button">Quét lại thư mục vừa chọn (${pdfCount(state.csaFiles)} report)</button>`
      : "";
    showPopup("Chọn CSA gốc", `
      <div class="stack">
        <label class="field">Đường dẫn CSA gốc <input id="csa-path" class="w-path" value="${escapeHtml(savedCsaPath())}"></label>
        <p class="note">App tự copy đường dẫn trên. Nếu hộp chọn mở nhầm chỗ, bấm Ctrl+V vào ô Folder rồi Enter. App đọc thẳng report sau ngày claim cuối, không copy file.</p>
        <p id="csa-path-error" class="skip"></p>
        <div class="row"><button id="csa-confirm" class="btn-run" type="button">Chọn CSA gốc và quét</button>${reuse}</div>
      </div>`);
    state.popupDone = () => resolve(null);
    const finish = (files) => {
      state.popupDone = null;
      hidePopup();
      resolve(files);
    };
    if (reuse) $("csa-reuse").onclick = () => finish(state.csaFiles);
    $("csa-confirm").onclick = async () => {
      const path = $("csa-path").value.trim();
      const files = await chooseCsaSource(path);
      if (!files.length) return;
      if (!pdfCount(files)) {
        $("csa-path-error").textContent = "Thư mục vừa chọn không có report PDF.";
        return;
      }
      if (path && path !== savedCsaPath()) saveCsaPath(path).catch(() => {});
      finish(files);
    };
  });
}

function pdfCount(files) {
  return files.filter((file) => file.name.toLowerCase().endsWith(".pdf")).length;
}

async function chooseCsaSource(path) {
  if (path) await navigator.clipboard.writeText(path).catch(() => {});
  return new Promise((resolve) => {
    const input = $("csa-picker");
    input.value = "";
    setProcessing("csa-picker", "Đang chờ chọn thư mục và đọc danh sách report...");
    const finish = (files) => {
      setProcessing("csa-picker", "");
      input.removeEventListener("change", onChange);
      input.removeEventListener("cancel", onCancel);
      resolve(files);
    };
    const onChange = () => finish([...(input.files || [])]);
    const onCancel = () => finish([]);
    input.addEventListener("change", onChange);
    input.addEventListener("cancel", onCancel);
    input.click();
  });
}

async function scanClaim() {
  if (state.claimBusy) return;
  if (!setupComplete(state.settings)) {
    openSettings();
    return;
  }
  if (!jobReady() || !(await bindJob(state.folders.job, true))) {
    setStatus("claim-status", "Chọn thư mục lưu trong Cấu hình.", "bad");
    logClaim("Chọn thư mục lưu trong Cấu hình.");
    return;
  }
  const scope = document.querySelector("input[name=scope]:checked").value;
  const problems = fieldProblems(state.settings, scope, readDateValue("city-date"), readDateValue("province-date"));
  if (problems.size) {
    setStatus("claim-status", "Thiếu hoặc sai ngày claim cuối / setting.", "bad");
    logClaim("Thiếu hoặc sai ngày claim cuối / setting.");
    return;
  }
  const sourceFiles = state.csaFresh ? state.csaFiles : await askCsaFiles();
  if (!sourceFiles) {
    setStatus("claim-status", "Chưa chọn thư mục CSA gốc.", "bad");
    logClaim("Chưa chọn thư mục CSA gốc.");
    return;
  }
  state.csaFiles = sourceFiles;
  state.csaFresh = false;
  setClaimBusy(true);
  try {
    const location = normalizeLocation(state.settings.LOCATION);
    const cutoff = scanCutoffDate(scope, location, readDateValue("city-date"), readDateValue("province-date"));
    setStatus("claim-status", "Đang tìm report sau ngày " + formatClaimDate(cutoff) + "...", "busy");
    await paintSoon();
    const serviceDates = await readServiceDates();
    const dateFormat = state.settings.PDF_DATE_FORMAT;
    const candidates = csaFilesToScan(sourceFiles, cutoff)
      .map((file) => ({ name: file.name, path: csaRelativePath(file), file, created: new Date(file.lastModified) }))
      .filter((item) => !knownOldReport(item, serviceDates[item.path], cutoff, dateFormat));
    const pdfs = [];
    for (let index = 0; index < candidates.length; index += 1) {
      const item = candidates[index];
      setStatus("claim-status", "Đang đọc report " + (index + 1) + "/" + candidates.length + ": " + item.name, "busy");
      await paintSoon();
      const bytes = new Uint8Array(await item.file.arrayBuffer());
      let text = "";
      try {
        text = await extractPdfText(bytes);
      } catch (error) {
        text = "";
      }
      pdfs.push({
        name: item.name,
        path: item.path || item.name,
        bytes,
        created: item.created,
        text,
      });
    }
    const records = pdfs.map((pdf) => [pdf.path, serviceDateRecord(pdf, location, dateFormat)]).filter(([, record]) => record);
    await rememberServiceDates(Object.fromEntries(records));
    const [, modes] = modesForScope(scope, location);
    if (modes[location]) modes[location].last_date = parseClaimDate(readDateValue("city-date"));
    if (modes.TINH) modes.TINH.last_date = parseClaimDate(readDateValue("province-date"));
    const result = previewGroups(pdfs, location, modes, state.settings.PDF_DATE_FORMAT);
    state.preview = result;
    state.manuals = [];
    renderPreview();
    const lines = [...result.logs];
    if (!pdfs.length) lines.push("Không có report nào sau ngày " + formatClaimDate(cutoff) + ".");
    logClaim(lines.join("\n") || "Không có dữ liệu mới.");
    const taken = Object.values(result.groups).reduce((sum, meta) => sum + meta.rows.length, 0);
    const skips = result.skips.filter((item) => item.short !== "Ngày cũ");
    const old = result.skips.length - skips.length;
    setStatus("claim-status", "Xong. Lấy " + taken + " dòng, loại " + skips.length + " report"
      + (old ? ", bỏ qua " + old + " report cũ" : "") + ".", "ok");
    if (skips.length) showSkipPopup(skips);
  } catch (error) {
    setStatus("claim-status", error.message || "Không đọc được report.", "bad");
    logClaim(error.message || "Không đọc được report.");
  } finally {
    setClaimBusy(false);
  }
}

function showSkipPopup(skips) {
  const blocks = skips.map((item) => {
    const date = item.date ? "<span class='skip-date'>" + escapeHtml(item.date) + "</span><span class='skip-reason'> - </span>" : "";
    const details = (item.details || []).map((line) => "<div>" + escapeHtml(line) + "</div>").join("");
    return "<div class='skip-block'>" + date + "<span class='skip-reason'>" + escapeHtml(item.short || "") + "</span>" + details + "</div>";
  }).join("");
  showPopup("Report bị loại", "<div class='skip-popup'><p><strong>Các report sau không đưa vào claim:</strong></p>" + blocks + "</div>");
}

async function exportClaim() {
  if (!state.preview || state.claimBusy) return;
  const expectedDate = await askExpectedDate();
  if (!expectedDate) return;
  if (state.folders.job) await bindJob(state.folders.job, true);
  const groups = rowsForExport(state.preview.groups, state.manuals);
  const tooLong = Object.entries(groups).find(([, meta]) => meta.rows.length > CLAIM_ROW_LIMIT);
  if (tooLong) {
    setStatus("claim-status", tooLong[0] + " có " + tooLong[1].rows.length + " dòng, mẫu claim chỉ chứa " + CLAIM_ROW_LIMIT + " dòng. Chưa xuất.", "bad");
    return;
  }
  const allowance = parseAllowance(state.settings.ALLOWANCE);
  const template = await withProcessing("Đang tải mẫu claim...", () => fetchBytes("templates/Template_Claim.xlsx"));
  const canWrite = state.folders.claim && await ensurePermission(state.folders.claim, true);
  const mode = chooseSaveMode(Boolean(canWrite));
  const stamp = todayStamp();
  const saved = [];
  const files = [];
  const missingPdf = [];
  const backups = [];
  setClaimBusy(true);
  try {
    for (const [tag, meta] of Object.entries(groups)) {
      if (!meta.rows.length) continue;
      let dayDir = null;
      if (mode === "folder") {
        const lastText = tag === "TINH" ? readDateValue("province-date") : readDateValue("city-date");
        const lastDate = parseClaimDate(lastText);
        let tagDir;
        try { tagDir = await state.folders.claim.getDirectoryHandle(tag); } catch { tagDir = null; }
        const newer = tagDir && lastDate ? newerFolderNames(await listChildNames(tagDir), lastDate).filter((name) => name !== stamp) : [];
        if (newer.length && !confirm("Có thư mục kết quả mới hơn ngày claim cuối: " + newer.join(", ") + ". Đổi tên thành backup rồi xuất?")) continue;
        const outTag = await getDirectory(state.folders.claim, tag, true);
        for (const name of [...newer, stamp]) {
          if (!(await directoryExists(outTag, name))) continue;
          const backup = backupFolderName(name, minuteStamp(), await listChildNames(outTag));
          try {
            await withProcessing("Đang đổi tên thư mục cũ thành " + backup + "...", () => backupDirectory(outTag, name, backup));
          } catch {
            throw new Error("Chưa đổi tên được thư mục cũ " + name + ". Không ghi đè.");
          }
          backups.push(tag + "/" + backup);
        }
        dayDir = await getDirectory(outTag, stamp, true);
      }
      setStatus("claim-status", "Đang xuất Excel " + tag, "busy");
      await paintSoon();
      const xlsx = await fillClaimWorkbook(template, state.settings, meta.rows, meta.is_tinh, allowance);
      const xlsxName = claimExcelName(tag);
      if (dayDir) await writeFile(dayDir, xlsxName, xlsx);
      files.push({
        name: xlsxName,
        bytes: xlsx,
        mime: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        saved: Boolean(dayDir),
        path: dayDir ? [state.folders.claim.name, tag, stamp, xlsxName].join("/") : "",
        root: dayDir ? state.folders.claim : null,
        parts: dayDir ? [tag, stamp] : [],
      });
      setStatus("claim-status", "Đang xuất PDF " + tag, "busy");
      await paintSoon();
      const pdf = await buildReportPdf(meta.rows, state.attachments.filter((item) => item.tag === tag));
      if (pdf) {
        const pdfName = claimPdfName(tag);
        if (dayDir) await writeFile(dayDir, pdfName, pdf);
        files.push({
          name: pdfName,
          bytes: pdf,
          mime: "application/pdf",
          saved: Boolean(dayDir),
          path: dayDir ? [state.folders.claim.name, tag, stamp, pdfName].join("/") : "",
          root: dayDir ? state.folders.claim : null,
          parts: dayDir ? [tag, stamp] : [],
        });
      } else {
        missingPdf.push(tag);
      }
      saved.push(mode === "folder" ? tag + "/" + stamp : tag);
    }
    state.claimFiles = files;
    renderResult("claim-result", files);
    if (!files.length) {
      setStatus("claim-status", "Không xuất được file nào.", "bad");
      logClaim("Không xuất được file nào.");
    } else {
      const where = mode === "folder"
        ? "thư mục " + state.folders.claim.name
        : "khối Kết quả xuất, bấm Tải hoặc Xem từng file";
      const done = "Xong. Đã tạo " + files.map((file) => file.name).join(", ") + ". Nơi lưu: " + where + "."
        + (missingPdf.length ? " Thiếu PDF nhóm " + missingPdf.join(", ") + "." : "")
        + (backups.length ? " Thư mục cũ đã đổi tên: " + backups.join(", ") + "." : "");
      setStatus("claim-status", done, missingPdf.length ? "bad" : "ok");
      logClaim(done);
    }
  } catch (error) {
    setStatus("claim-status", error.message || "Không xuất được claim.", "bad");
    logClaim(error.message || "Không xuất được claim.");
    setClaimBusy(false);
    return;
  }
  setClaimBusy(false);

  const rows = Object.values(groups).flatMap((meta) => meta.rows.filter((row) => !row.manual));
  state.claimHistory = rememberClaimExport(state.claimHistory, {
    rows, manual: state.manuals, scope: document.querySelector("input[name=scope]:checked").value,
    city_date: readDateValue("city-date"), province_date: readDateValue("province-date"),
    location: state.settings.LOCATION, attachments: state.attachments.map((item) => ({ name: item.name, tag: item.tag })),
  }, new Date().toISOString());
  try {
    await withProcessing("Đang lưu lịch sử...", () => saveClaimHistory(state.user.uid, state.claimHistory));
  } catch {
    logClaim(($("claim-log").textContent || "") + "\nChưa lưu được lịch sử lên tài khoản.");
  }
  if (!saved.length) return;
  const savedTags = new Set(saved.map((item) => String(item).split("/")[0]));
  const exportedRows = [];
  for (const [tag, meta] of Object.entries(groups)) {
    if (savedTags.has(tag)) exportedRows.push(...meta.rows);
  }
  const exportedAt = new Date().toISOString();
  const item = makeJobItem({
    label: state.claimHistory[0] ? state.claimHistory[0].label : "Job",
    due_amount: jobDueAmount(exportedRows, allowance),
  }, expectedDate, exportedAt);
  const ok = await persistTracking((saved) => [item, ...saved]);
  if (!ok) logClaim(($("claim-log").textContent || "") + "\nChưa lưu được khoản theo dõi.");
}

function settingsFormHtml() {
  const s = state.settings;
  const paths = savePaths(s);
  const formats = PDF_DATE_FORMATS.map((item) => "<option" + (item === s.PDF_DATE_FORMAT ? " selected" : "") + ">" + item + "</option>").join("");
  return `
    <div class="stack">
      <div class="row">
        <button type="button" class="btn-save" data-save-settings>Lưu</button>
        <button type="button" class="btn-danger" id="clear-settings">Xóa setting</button>
      </div>
      <p data-settings-status class="note"></p>
      <label class="field">Tên hiển thị <input id="set-display" class="w-text" maxlength="40" value="${escapeHtml(state.display)}"></label>
      <label class="field">Khu vực
        <select id="set-location" class="w-short"><option value="">Chọn</option><option ${s.LOCATION === "HCM" ? "selected" : ""}>HCM</option><option ${s.LOCATION === "HN" ? "selected" : ""}>HN</option></select>
      </label>
      <div class="card stack">
        <strong>Đường dẫn CSA gốc</strong>
        <label class="field">Tên tài khoản Windows <input id="set-win-user" class="w-text" value="${escapeHtml(s.WIN_USER || "")}"></label>
        <div class="path-row">
          <input id="set-csa-source" aria-label="Đường dẫn CSA gốc" value="${escapeHtml(savedCsaPath())}">
          <button type="button" class="btn-accent" id="pick-csa-source">Chọn CSA gốc</button>
        </div>
        <p id="csa-source-status" class="note">Nhập tên tài khoản Windows để có đường dẫn. App tự copy đường dẫn này, chỉ cần Ctrl+V vào ô Folder của hộp chọn.</p>
        <strong>Đường dẫn lưu file xuất</strong>
        <div class="path-row">
          <input id="set-job-path" aria-label="Đường dẫn lưu file xuất" value="${escapeHtml(savedJobPath())}">
          <button type="button" class="btn-accent" id="pick-job">Chọn nơi lưu</button>
        </div>
        <p id="job-status" class="note">Trình duyệt chỉ cho app biết tên thư mục. Muốn hiện đủ đường dẫn thì gõ thêm phần phía trước.</p>
        <div id="save-path-lines" class="stack ${paths ? "" : "hidden"}">
          <label class="field">1. Đường dẫn chứa report <input id="set-report-dir" class="w-path" value="${escapeHtml(paths?.report)}"></label>
          <label class="field">2. Đường dẫn chứa OT <input id="set-ot-dir" class="w-path" value="${escapeHtml(paths?.ot)}"></label>
        </div>
      </div>
      <div class="card stack" id="template-drop">
        <strong>Template</strong>
        <div class="row">
          <button type="button" class="btn-accent" id="set-claim-tpl">Chọn Template Claim</button>
          <span id="claim-tpl-status" class="note"></span>
        </div>
        <div class="row">
          <button type="button" class="btn-accent" id="set-ot-tpl">Chọn Template OT</button>
          <span id="ot-tpl-status" class="note"></span>
        </div>
        <p class="note">Bấm nút để chọn, hoặc kéo thả file vào khung này (file nằm trong AppData thì phải kéo thả). App chỉ đọc thông tin trong file để điền các ô bên dưới, file xuất luôn theo mẫu chuẩn của app. Cũng có thể điền tay.</p>
      </div>
      <label class="field">Tên tiếng Việt <input id="set-vi" class="w-text" value="${escapeHtml(s.STAFF_NAME_VI)}"></label>
      <label class="field">Tên tiếng Anh <input id="set-en" class="w-text" value="${escapeHtml(s.STAFF_NAME_EN)}"></label>
      <label class="field">Mã nhân viên <input id="set-emp" class="w-short" value="${escapeHtml(s.EMP_CODE)}"></label>
      <label class="field">Số tài khoản <input id="set-account" class="w-text" value="${escapeHtml(s.ACCOUNT)}"></label>
      <label class="field">Ngân hàng <input id="set-bank" class="w-text" value="${escapeHtml(s.BANK)}"></label>
      <label class="field">Chi nhánh <input id="set-branch" class="w-text" value="${escapeHtml(s.BRANCH)}"></label>
      <label class="field">Tiền ăn <input id="set-allowance" class="w-money" value="${formatMoney(s.ALLOWANCE)}"></label>
      <label class="field">Tiền qua đêm <input id="set-overnight" class="w-money" value="${formatMoney(s.OVERNIGHT)}"></label>
      <label class="field">Định dạng ngày PDF <select id="set-datefmt" class="w-text">${formats}</select></label>
      <label class="field">OT người làm <input id="set-ot-by" class="w-text" value="${escapeHtml(s.OT_REQUEST_BY)}"></label>
      <label class="field">OT chức danh <input id="set-ot-pos" class="w-text" value="${escapeHtml(s.OT_POSITION)}"></label>
      <label class="field">OT phòng <input id="set-ot-dep" class="w-text" value="${escapeHtml(s.OT_DEPARTMENT)}"></label>
      <label class="field">OT quản lý <input id="set-ot-mgr" class="w-text" value="${escapeHtml(s.OT_MANAGER)}"></label>
      <label class="field">Khung giờ OT <span class="pair equal"><input id="set-ot-start" class="w-time" value="${s.OT_WINDOW_START || "07:15"}"><input id="set-ot-end" class="w-time" value="${s.OT_WINDOW_END || "18:15"}"></span></label>
      <div class="stack">
        <strong>Ngày lễ</strong>
        <div class="row">
          <label class="field">Ngày <input id="holiday-date" class="w-date" type="date"></label>
          <button type="button" class="btn-accent" id="holiday-add">Thêm</button>
        </div>
        <p id="holiday-error" class="skip"></p>
        <input type="hidden" id="set-holidays" value="${s.OT_HOLIDAYS || ""}">
        <div id="holiday-board" class="months"></div>
      </div>
      <p data-settings-status class="note"></p>
      <button type="button" class="btn-save" data-save-settings>Lưu</button>
    </div>`;
}

function readSettingsForm() {
  const next = { ...state.settings };
  next.LOCATION = $("set-location").value;
  next.OUTPUT_DIR = jobPathFromOutput($("set-job-path").value);
  next.REPORT_DIR = jobPathFromOutput($("set-report-dir").value);
  next.OT_OUTPUT_DIR = jobPathFromOutput($("set-ot-dir").value);
  next.WIN_USER = $("set-win-user").value.trim();
  next.SOURCE_DIR = $("set-csa-source").value.trim() || csaSourcePath(next.WIN_USER);
  next.STAFF_NAME_VI = $("set-vi").value.trim();
  next.STAFF_NAME_EN = $("set-en").value.trim();
  next.EMP_CODE = $("set-emp").value.trim();
  next.ACCOUNT = $("set-account").value.trim();
  next.BANK = $("set-bank").value.trim();
  next.BRANCH = $("set-branch").value.trim();
  next.ALLOWANCE = String(parseAllowance($("set-allowance").value) || "");
  next.OVERNIGHT = String(parseAllowance($("set-overnight").value) || "");
  next.PDF_DATE_FORMAT = $("set-datefmt").value;
  next.OT_REQUEST_BY = $("set-ot-by").value.trim();
  next.OT_POSITION = $("set-ot-pos").value.trim();
  next.OT_DEPARTMENT = $("set-ot-dep").value.trim();
  next.OT_MANAGER = $("set-ot-mgr").value.trim();
  next.OT_WINDOW_START = $("set-ot-start").value.trim();
  next.OT_WINDOW_END = $("set-ot-end").value.trim();
  next.OT_HOLIDAYS = $("set-holidays").value.trim();
  next.SETUP_DONE = "1";
  return next;
}

function renderHolidayBoard() {
  const text = $("set-holidays").value;
  const dates = parseDateList(text).dates;
  const years = new Set(dates.map((date) => date.getFullYear()));
  $("holiday-board").innerHTML = holidayColumns(text).map((column, index) => {
    const chips = column.map((date) => "<button type='button' class='chip' data-day='" + dateKey(date) + "'>" + holidayChip(date, years) + "</button>").join("");
    return "<div class='month'><strong>Tháng " + (index + 1) + "</strong>" + chips + "</div>";
  }).join("");
  $("holiday-board").querySelectorAll("[data-day]").forEach((button) => {
    button.onclick = () => {
      $("set-holidays").value = removeHoliday($("set-holidays").value, button.dataset.day);
      $("holiday-error").textContent = "";
      renderHolidayBoard();
    };
  });
}

function bindHolidayBoard() {
  renderHolidayBoard();
  const add = () => {
    const result = addHoliday($("set-holidays").value, readDateValue("holiday-date"));
    if (!result.ok) {
      $("holiday-error").textContent = result.message;
      return;
    }
    $("set-holidays").value = result.text;
    $("holiday-date").value = "";
    $("holiday-error").textContent = "";
    renderHolidayBoard();
  };
  $("holiday-add").onclick = add;
  $("holiday-date").onkeydown = (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      add();
    }
  };
}

function fillFromTemplate(statusId, name, fields, inputs) {
  let filled = 0;
  for (const [key, id] of Object.entries(inputs)) {
    if (!fields[key]) continue;
    $(id).value = fields[key];
    filled += 1;
  }
  const total = Object.keys(inputs).length;
  $(statusId).textContent = name + ": đã điền " + filled + "/" + total + " ô."
    + (filled < total ? " Ô còn lại không có trong file, điền tay." : "") + " Bấm Lưu để dùng.";
}

function openSettings() {
  const draft = { job: state.folders.job, jobPicked: false, csaFiles: [] };
  let shownRoot = savedJobPath();
  const pathInputs = ["set-report-dir", "set-ot-dir"];
  const showRoot = (root) => {
    if (!root) return;
    if (shownRoot) pathInputs.forEach((id) => { $(id).value = rebasePath(shownRoot, root, $(id).value); });
    shownRoot = root;
    $("save-path-lines").classList.remove("hidden");
  };
  showPopup("Cấu hình", settingsFormHtml());
  bindHolidayBoard();
  $("set-win-user").oninput = () => {
    const generated = csaSourcePath($("set-win-user").value);
    const current = $("set-csa-source").value.trim();
    if (!current || !/[\\/]/.test(current) || current === csaSourcePath(state.settings.WIN_USER)
      || /^C:\\Users\\[^\\]*\\AppData\\Roaming\\Mettler Toledo\\/i.test(current) || isCsaDestPath(current)) {
      $("set-csa-source").value = generated;
    }
  };
  $("set-job-path").oninput = () => {
    const root = jobPathFromOutput($("set-job-path").value);
    if (shownRoot) showRoot(root);
  };
  $("pick-job").onclick = async () => {
    let handle;
    let names;
    try {
      handle = await pickFolder();
      names = await listChildNames(handle);
    } catch (error) {
      if (error?.name !== "AbortError") $("job-status").textContent = "Chưa mở được thư mục này. Chọn thư mục khác.";
      return;
    }
    if (!folderLeafName(handle.name)) {
      $("job-status").textContent = "Chọn một thư mục, không chọn cả ổ đĩa.";
      return;
    }
    draft.job = handle;
    draft.jobPicked = true;
    const typed = jobPathFromOutput($("set-job-path").value);
    const root = folderLeafName(typed).toLowerCase() === handle.name.toLowerCase() ? typed : handle.name;
    const paths = savePaths({ OUTPUT_DIR: root }, looksLikeClaimFolder(handle.name, names));
    shownRoot = "";
    showRoot(root);
    $("set-job-path").value = root;
    $("set-report-dir").value = paths.report;
    $("set-ot-dir").value = paths.ot;
    $("job-status").textContent = "Đã chọn thư mục " + handle.name + ". Muốn hiện đủ đường dẫn thì gõ thêm phần phía trước. Thư mục con được tạo khi bấm Lưu.";
  };
  $("pick-csa-source").onclick = async () => {
    const files = await chooseCsaSource($("set-csa-source").value.trim());
    if (!files.length) return;
    const count = pdfCount(files);
    const name = String(files[0].webkitRelativePath || "").split("/")[0];
    draft.csaFiles = count ? files : [];
    if (count && !$("set-csa-source").value.trim()) $("set-csa-source").value = name;
    $("csa-source-status").textContent = count
      ? "Đã chọn " + name + ": " + count + " report. App đọc khi bấm Chạy."
      : "Thư mục " + name + " không có report PDF.";
  };
  $("clear-settings").onclick = async () => {
    if (!confirm("Xóa toàn bộ cấu hình và cache thư mục của tài khoản này? Lịch sử vẫn giữ.")) return;
    try {
      const blank = defaultSettings();
      await withProcessing("Đang xóa cấu hình...", async () => {
        await saveSettings(state.user.uid, blank);
        await clearTemplate(state.user.uid, "claim");
        await clearTemplate(state.user.uid, "ot");
        for (const kind of ["job", "claim", "csa", "ot", "csa-dates", "csa-service-dates"]) await forgetFolder(kind);
      });
      state.settings = blank;
      state.folders.job = null;
      state.folders.claim = null;
      state.folders.ot = null;
      state.csaFiles = [];
      state.csaFresh = false;
      state.settingsDirty = false;
      paintFolderStatus();
      paintOtIdentity();
      openSettings();
    } catch {
      alert("Chưa xóa được cấu hình. Kiểm tra mạng rồi thử lại.");
    }
  };
  ["set-allowance", "set-overnight"].forEach((id) => bindMoneyInput($(id)));
  const useClaimTemplate = async (file) => {
    const bytes = new Uint8Array(await file.arrayBuffer());
    if (!(await workbookHasClaimSheet(bytes))) {
      $("claim-tpl-status").textContent = file.name + ": không có sheet MTVN-Period expenses, chưa dùng file này.";
      return;
    }
    const cells = [[4, 1], [4, 4], [6, 1], [7, 1], [8, 1]];
    const fields = fieldsFromClaimTemplate(...await Promise.all(cells.map(([row, col]) => claimSheetValue(bytes, row, col))));
    fillFromTemplate("claim-tpl-status", file.name, fields, {
      STAFF_NAME_VI: "set-vi", STAFF_NAME_EN: "set-en", EMP_CODE: "set-emp",
      ACCOUNT: "set-account", BANK: "set-bank", BRANCH: "set-branch",
    });
  };
  const useOtTemplate = async (file) => {
    const bytes = new Uint8Array(await file.arrayBuffer());
    const issue = await otTemplateIssue(bytes);
    if (issue) {
      $("ot-tpl-status").textContent = file.name + ": " + issue;
      return;
    }
    fillFromTemplate("ot-tpl-status", file.name, await readOtTemplateFields(bytes), {
      OT_REQUEST_BY: "set-ot-by", OT_POSITION: "set-ot-pos", OT_DEPARTMENT: "set-ot-dep", OT_MANAGER: "set-ot-mgr",
    });
  };
  const chooseTemplate = async (statusId, description, accept, use) => {
    const [file] = await pickFiles("template", description, accept);
    if (file) await withProcessing("Đang đọc " + file.name + "...", () => use(file));
    else $(statusId).textContent = "Chưa chọn file. Nếu trình duyệt báo thư mục có file hệ thống, kéo thả file từ thư mục đó vào khung này.";
  };
  $("set-claim-tpl").onclick = () => chooseTemplate("claim-tpl-status", "Excel",
    { "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": [".xlsx"] }, useClaimTemplate);
  $("set-ot-tpl").onclick = () => chooseTemplate("ot-tpl-status", "Word",
    { "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"] }, useOtTemplate);
  $("template-drop").ondragover = (event) => event.preventDefault();
  $("template-drop").ondrop = async (event) => {
    event.preventDefault();
    for (const file of [...event.dataTransfer.files]) {
      const name = file.name.toLowerCase();
      if (name.endsWith(".xlsx")) await withProcessing("Đang đọc " + file.name + "...", () => useClaimTemplate(file));
      else if (name.endsWith(".docx")) await withProcessing("Đang đọc " + file.name + "...", () => useOtTemplate(file));
    }
  };
  const saveButtons = [...$("popup-body").querySelectorAll("[data-save-settings]")];
  const showSaveStatus = (text, bad) => {
    $("popup-body").querySelectorAll("[data-settings-status]").forEach((line) => {
      line.textContent = text;
      line.classList.toggle("skip", Boolean(bad));
    });
  };
  const save = async () => {
    saveButtons.forEach((button) => { button.disabled = true; });
    try {
      const problem = await withProcessing("Đang lưu cấu hình...", () => saveSettingsDraft(draft, (text) => showSaveStatus(text, false)));
      if (problem) showSaveStatus(problem, true);
      else hidePopup();
    } finally {
      saveButtons.forEach((button) => { button.disabled = false; });
    }
  };
  saveButtons.forEach((button) => { button.onclick = save; });
}

function settingsProblem(next, draft) {
  if (!next.SOURCE_DIR) return "Nhập tên tài khoản Windows hoặc chọn đường dẫn CSA gốc.";
  if (!next.OUTPUT_DIR) return "Chọn đường dẫn lưu file xuất.";
  if (!draft.job && next.OUTPUT_DIR !== savedJobPath()) return "Bấm Chọn nơi lưu để app được phép ghi vào thư mục.";
  if (draft.job && folderLeafName(next.OUTPUT_DIR).toLowerCase() !== draft.job.name.toLowerCase()) {
    return "Đường dẫn lưu phải kết thúc bằng thư mục đã chọn: " + draft.job.name + ".";
  }
  return savePathProblem(next.OUTPUT_DIR, next.REPORT_DIR, next.OT_OUTPUT_DIR);
}

async function saveSettingsDraft(draft, onProgress) {
  const next = readSettingsForm();
  const problem = settingsProblem(next, draft);
  if (problem) return problem;
  onProgress("Đang lưu...");
  const previous = { ...state.folders };
  if (draft.job) {
    const names = await listChildNames(draft.job).catch(() => []);
    const untouched = !state.settings.REPORT_DIR && next.REPORT_DIR === savePaths({ OUTPUT_DIR: next.OUTPUT_DIR }).report;
    if (!draft.jobPicked && untouched && looksLikeClaimFolder(draft.job.name, names)) next.REPORT_DIR = next.OUTPUT_DIR;
    if (!(await bindJob(draft.job, true, true, next)) || !state.folders.ot) {
      state.folders = previous;
      return "Chưa tạo được thư mục trong " + draft.job.name + ". Cho phép ghi rồi bấm Lưu lại.";
    }
  }
  try {
    const display = $("set-display").value.trim() || state.login;
    if (display !== state.display) {
      await saveProfile(state.user.uid, { login: state.login, display });
      state.display = display;
      $("who").textContent = display;
    }
    await saveSettings(state.user.uid, next);
    if (draft.jobPicked) await rememberFolder("job", draft.job);
  } catch {
    state.folders = previous;
    return "Chưa lưu được. Kiểm tra mạng rồi bấm Lưu lại.";
  }
  state.settings = next;
  paintFolderStatus();
  paintOtIdentity();
  if (draft.csaFiles.length) {
    state.csaFiles = draft.csaFiles;
    state.csaFresh = true;
  }
  return "";
}

function paintOtIdentity() {
  const s = state.settings;
  $("ot-identity").textContent = [s.OT_REQUEST_BY, s.OT_POSITION, s.OT_DEPARTMENT, s.OT_MANAGER].filter(Boolean).join(" · ");
}

const CLOCK_LABELS = { start_time: "Giờ bắt đầu", end_time: "Giờ kết thúc", break_time: "Break time" };

function clockBoxHtml(key, value) {
  return `<span class="combo"><input data-k="${key}" class="w-time" autocomplete="off" aria-label="${CLOCK_LABELS[key]}" value="${escapeHtml(value)}"><button type="button" tabindex="-1" aria-label="Chọn ${CLOCK_LABELS[key]}">▾</button><span class="combo-list hidden"></span></span>`;
}

// Bound before the form's own change listener, so the form stores the tidied text.
function bindClockBox(box) {
  const input = box.querySelector("input");
  const list = box.querySelector(".combo-list");
  const choices = input.dataset.k === "break_time" ? BREAK_CHOICES : TIME_CHOICES;
  const mark = () => {
    const issue = clockIssue(input.value, choices);
    input.classList.toggle("bad", Boolean(issue));
    input.title = issue;
  };
  const close = () => list.classList.add("hidden");
  const open = () => {
    list.innerHTML = choices.map((item) => "<span class='combo-item" + (item === input.value ? " picked" : "") + "'>" + item + "</span>").join("");
    list.classList.remove("hidden");
    const picked = list.querySelector(".picked");
    if (picked) list.scrollTop = picked.offsetTop - 60;
  };
  input.addEventListener("change", () => {
    input.value = tidyClock(input.value);
    mark();
  });
  input.addEventListener("click", open);
  input.addEventListener("input", close);
  input.addEventListener("blur", close);
  input.addEventListener("keydown", (event) => {
    if (event.key === "Escape") close();
    if (event.key === "ArrowDown") open();
  });
  // mousedown would take the focus away and close the list before the click lands.
  box.querySelector("button").onmousedown = (event) => {
    event.preventDefault();
    if (!list.classList.contains("hidden")) return close();
    input.focus();
    open();
  };
  list.onmousedown = (event) => {
    event.preventDefault();
    if (!event.target.classList.contains("combo-item")) return;
    input.value = event.target.textContent;
    input.dispatchEvent(new Event("change", { bubbles: true }));
    close();
  };
  mark();
}

function renderOtForms() {
  const host = $("ot-forms");
  host.innerHTML = "";
  state.otForms.forEach((form, index) => {
    const card = document.createElement("div");
    card.className = "card stack";
    card.innerHTML = `
      <strong>Form ${index + 1}</strong>
      <div class="row">
        <label><input type="radio" name="span-${index}" value="same" ${form.span_mode === "same" ? "checked" : ""}> Trong ngày</label>
        <label><input type="radio" name="span-${index}" value="count" ${form.span_mode === "count" ? "checked" : ""}> Số ngày</label>
        <input data-k="day_count" class="w-time" value="${form.day_count}" size="3">
      </div>
      <div class="fields">
        <div class="field">Bắt đầu <span class="pair"><input data-k="start_date" class="w-date" type="date" value="${toIsoDate(form.start_date)}">${clockBoxHtml("start_time", form.start_time)}</span></div>
        <div class="field">Kết thúc <span class="pair"><input data-k="end_date" class="w-date" type="date" value="${toIsoDate(form.end_date)}">${clockBoxHtml("end_time", form.end_time)}</span></div>
      </div>
      <label class="field">Job <input data-k="job" class="w-wide" value="${form.job}"></label>
      <label class="field">Customer <input data-k="customer" class="w-wide" value="${form.customer}"></label>
      <label class="field">WO <input data-k="wo" class="w-text" value="${form.wo}"></label>
      <div class="field">Break time ${clockBoxHtml("break_time", form.break_time)}</div>
      <div class="row">
        <button type="button" class="btn-accent" data-copy ${index === 0 ? "disabled" : ""}>Copy từ form trước</button>
        <button type="button" class="btn-danger" data-del ${state.otForms.length === 1 ? "disabled" : ""}>Xóa</button>
        <button type="button" class="btn-run" data-export-one>Xuất PDF</button>
      </div>`;
    card.querySelectorAll(".combo").forEach(bindClockBox);
    card.querySelectorAll("[data-k]").forEach((input) => {
      input.addEventListener("change", () => {
        form[input.dataset.k] = input.type === "date" ? fromIsoDate(input.value) : input.value;
        const key = input.dataset.k;
        if (key === "start_date" || key === "day_count" || key === "end_date") {
          if (form.span_mode === "same" && form.start_date) form.end_date = form.start_date;
          if (form.span_mode === "count") {
            const end = endDateForCount(parseDate(form.start_date), form.day_count);
            if (end) form.end_date = formatDate(end);
          }
          renderOtForms();
        }
      });
    });
    card.querySelectorAll("input[name=span-" + index + "]").forEach((radio) => {
      radio.addEventListener("change", () => {
        form.span_mode = radio.value;
        renderOtForms();
      });
    });
    card.querySelector("[data-copy]").onclick = () => {
      const prev = state.otForms[index - 1];
      form.job = prev.job; form.customer = prev.customer; form.wo = prev.wo;
      renderOtForms();
    };
    card.querySelector("[data-del]").onclick = () => {
      state.otForms.splice(index, 1);
      renderOtForms();
    };
    card.querySelector("[data-export-one]").onclick = () => exportOt(false, [form]);
    host.appendChild(card);
  });
}

function formPlan(form) {
  const startDate = parseDate(form.start_date);
  const endDate = parseDate(form.end_date || form.start_date);
  const startClock = parseClock(form.start_time);
  const endClock = parseClock(form.end_time);
  if (!startDate || !endDate || !startClock || !endClock) return { code: "bad_range", message: "Ngày hoặc giờ chưa đúng.", files: [] };
  const timeIssue = clockIssue(form.start_time, TIME_CHOICES) || clockIssue(form.end_time, TIME_CHOICES) || clockIssue(form.break_time, BREAK_CHOICES);
  if (timeIssue) return { code: "bad_time", message: timeIssue, files: [] };
  const holidays = parseDateList(state.settings.OT_HOLIDAYS).dates;
  const makeup = parseDateList(state.settings.OT_MAKEUP_WORK).dates;
  const plan = calculate(
    combine(startDate, startClock),
    combine(endDate, endClock),
    holidays,
    makeup,
    form.holiday_flags,
    form.overnight_mode,
    parseClock(state.settings.OT_WINDOW_START),
    parseClock(state.settings.OT_WINDOW_END),
  );
  plan.reason = buildReason(form.job, form.customer, form.wo);
  plan.break_time = form.break_time;
  plan.form = form;
  return plan;
}

async function previewOt() {
  if (state.otBusy) return;
  setStatus("ot-status", "Đang tính xem trước OT...", "busy");
  await paintSoon();
  const plans = [];
  for (const form of state.otForms) {
    const plan = formPlan(form);
    if (plan.need_choice) {
      const keep = confirm("Ca kéo sang ngày hôm sau. OK = Giữ 1 file. Cancel = Tách 2 file.");
      form.overnight_mode = keep ? "keep" : "split";
      plans.push(formPlan(form));
    } else {
      plans.push(plan);
    }
  }
  const batch = batchFiles(plans, parseClock(state.settings.OT_WINDOW_START), parseClock(state.settings.OT_WINDOW_END));
  const box = $("ot-preview");
  box.classList.remove("hidden");
  box.textContent = (batch.message || "") + "\n" + batch.files.map((file) => file.pdf_name + " · " + file.rows.length + " dòng").join("\n");
  if (batch.message) showPopup("Phần giờ OT", "<pre>" + batch.message.replace(/</g, "") + "</pre>");
  setStatus("ot-status", batch.code ? (batch.message || "Không xem trước được.") : ("Xong. Xem trước " + batch.files.length + " file."), batch.code ? "bad" : "ok");
  return { plans, batch };
}

async function exportOt(printAfter, forms) {
  if (state.otBusy) return;
  const chosen = forms || state.otForms;
  const preview = [];
  for (const form of chosen) {
    if (!buildReason(form.job, form.customer, form.wo)) {
      setStatus("ot-status", "Cần đủ Job, Customer và WO.", "bad");
      $("ot-log").textContent = "Cần đủ Job, Customer và WO.";
      return;
    }
    let plan = formPlan(form);
    if (plan.need_choice) {
      const keep = confirm("Ca kéo sang ngày hôm sau. OK = Giữ 1 file. Cancel = Tách 2 file.");
      form.overnight_mode = keep ? "keep" : "split";
      plan = formPlan(form);
    }
    preview.push(plan);
  }
  const batch = batchFiles(preview, parseClock(state.settings.OT_WINDOW_START), parseClock(state.settings.OT_WINDOW_END));
  if (batch.code || !batch.files.length) {
    setStatus("ot-status", batch.message || "Không xuất được.", "bad");
    $("ot-log").textContent = batch.message || "Không xuất được.";
    return;
  }
  if (printAfter && !confirm("Xuất và in " + batch.files.length + " file?")) return;
  const expectedDate = await askExpectedDate();
  if (!expectedDate) return;
  if (state.folders.job) await bindJob(state.folders.job, true);
  const template = await withProcessing("Đang tải mẫu OT...", () => fetchBytes("templates/OT Form.docx"));
  const issue = await otTemplateIssue(template);
  if (issue) {
    setStatus("ot-status", issue, "bad");
    $("ot-log").textContent = issue;
    return;
  }
  const person = {
    request_by: state.settings.OT_REQUEST_BY,
    position: state.settings.OT_POSITION,
    department: state.settings.OT_DEPARTMENT,
    manager: state.settings.OT_MANAGER,
  };
  const canWrite = state.folders.ot && await ensurePermission(state.folders.ot, true);
  const saved = [];
  setOtBusy(true);
  try {
    for (const plan of preview) {
      for (const file of plan.files) {
        file.reason = plan.reason;
        file.break_time = plan.break_time;
        const docx = await fillOtDocx(template, file, person, plan.reason, plan.break_time);
        setStatus("ot-status", "Đang chuyển PDF " + file.pdf_name, "busy");
        $("ot-log").textContent = "Đang chuyển PDF " + file.pdf_name + "...";
        await paintSoon();
        const pdf = await convertDocxToPdf(docx);
        if (!pdfLooksValid(pdf)) throw new Error("Không tạo được PDF OT.");
        if (canWrite) {
          if (await fileExists(state.folders.ot, file.pdf_name)) {
            if (!confirm("File " + file.pdf_name + " đã có. Ghi đè?")) continue;
          }
          await writeFile(state.folders.ot, file.pdf_name, pdf);
        }
        saved.push({
          name: file.pdf_name,
          bytes: pdf,
          file,
          break_time: plan.break_time,
          saved: Boolean(canWrite),
          path: canWrite ? state.folders.ot.name + "/" + file.pdf_name : "",
          root: canWrite ? state.folders.ot : null,
          parts: [],
        });
      }
    }
  } catch (error) {
    setStatus("ot-status", error.message || "Không xuất được PDF OT.", "bad");
    $("ot-log").textContent = error.message || "Không xuất được PDF OT.";
    setOtBusy(false);
    return;
  }
  setOtBusy(false);
  state.otFiles = saved.map((item) => ({
    name: item.name,
    bytes: item.bytes,
    mime: "application/pdf",
    saved: item.saved,
    path: item.path,
    root: item.root,
    parts: item.parts,
  }));
  renderResult("ot-result", state.otFiles);
  const where = canWrite ? ("thư mục " + state.folders.ot.name) : "khối Kết quả xuất, bấm Tải hoặc Xem từng file";
  const done = "Xong. Đã tạo " + saved.map((item) => item.name).join(", ") + ". Nơi lưu: " + where + ".";
  setStatus("ot-status", done, saved.length ? "ok" : "bad");
  $("ot-log").textContent = done;
  state.otHistory = rememberOtExport(state.otHistory, chosen, new Date().toISOString());
  try { await withProcessing("Đang lưu lịch sử...", () => saveOtHistory(state.user.uid, state.otHistory)); } catch { $("ot-log").textContent += " Chưa lưu được lịch sử."; }
  if (saved.length) {
    const exportedAt = new Date().toISOString();
    const lines = saved.map((item) => ({
      request_date: item.file.request_date || "",
      description: item.file.reason || "",
      hours: otFileHours(item.file, item.break_time),
    }));
    const item = makeOtItem(lines, expectedDate, exportedAt, state.otHistory[0] ? state.otHistory[0].label : "OT");
    const ok = await persistTracking((saved) => [item, ...saved]);
    if (!ok) $("ot-log").textContent += " Chưa lưu được khoản theo dõi.";
  }
  if (printAfter) {
    for (const item of saved) {
      const url = URL.createObjectURL(new Blob([item.bytes], { type: "application/pdf" }));
      const frame = document.createElement("iframe");
      frame.style.display = "none";
      frame.src = url;
      document.body.appendChild(frame);
      frame.onload = () => frame.contentWindow.print();
    }
  }
}

async function enterApp(user) {
  const loading = Promise.all([loadAccountData(user.uid), restoreFolder("job").catch(() => null)]);
  loading.catch(() => {});
  const status = await accountStatus(user.uid);
  if (status.disabled) {
    await logoutAccount();
    $("auth-error").textContent = "Tài khoản đã bị xóa hoặc vừa được reset mật khẩu. Đăng nhập lại.";
    return;
  }
  state.user = user;
  state.login = state.login || status.profile.login || user.email.split("@")[0];
  state.display = status.profile.display || state.login;
  $("auth-screen").classList.add("hidden");
  $("change-screen").classList.toggle("hidden", !status.mustChange);
  if (status.mustChange) return;
  const [data, job] = await loading;
  state.settings = mergeSettings(defaultSettings(), data.settings || {});
  state.claimHistory = data.claimHistory;
  state.otHistory = data.otHistory;
  state.tracking = data.tracking;
  state.trackingError = data.trackingError || "";
  state.csaFiles = [];
  state.csaFresh = false;
  state.folders.job = job;
  state.folders.claim = null;
  if (state.folders.job) {
    try {
      await bindJob(state.folders.job, false, false);
    } catch {
      state.folders.claim = null;
    }
  }
  $("app-screen").classList.remove("hidden");
  $("who").textContent = state.display;
  $("btn-admin").classList.toggle("hidden", state.login !== ADMIN_LOGIN);
  paintFolderStatus();
  paintOtIdentity();
  renderOtForms();
  applyScopeLock();
  if (!supportsFolders()) {
    showMainTab("track");
    return;
  }
  if (setupComplete(state.settings)) return;
  if (state.login === ADMIN_LOGIN) openAccounts();
  else openSettings();
}

async function openAccounts() {
  showPopup("Quản lý tài khoản", "<p>Đang tải...</p>");
  $("popup").querySelector(".popup").classList.add("popup-wide");
  let accounts;
  try {
    accounts = await withProcessing("Đang tải danh sách tài khoản...", listAccounts);
  } catch (error) {
    $("popup-body").innerHTML = "<p class='skip'>" + (permissionDenied(error)
      ? "Firebase chưa cho tài khoản này quyền quản trị. Publish rules mới trong Realtime Database rồi mở lại."
      : "Chưa tải được danh sách. Kiểm tra mạng rồi mở lại.") + "</p>";
    return;
  }
  $("popup-body").innerHTML = "<p>Có <strong>" + accounts.length + "</strong> tài khoản.</p><table><thead><tr><th>#</th><th>Tên hiển thị</th><th>Tên đăng nhập</th><th>Tình trạng</th><th></th></tr></thead><tbody>"
    + accounts.map((account, index) => "<tr><td>" + (index + 1) + "</td><td>" + escapeHtml(account.display) + "</td><td>" + escapeHtml(account.login) + "</td><td>"
      + (account.login === ADMIN_LOGIN ? "Quản trị" : account.mustChange ? "Chờ đổi mật khẩu" : "Đang dùng") + "</td><td>"
      + (account.login === ADMIN_LOGIN ? "" : "<button type='button' class='btn-accent' data-reset='" + index + "'>Reset mật khẩu</button> <button type='button' class='btn-danger' data-remove='" + index + "'>Xóa</button>")
      + "</td></tr>").join("") + "</tbody></table>";
  const act = async (question, text, work) => {
    if (!confirm(question)) return;
    try {
      await withProcessing(text, work);
    } catch {
      alert("Chưa làm được. Kiểm tra mạng và quyền quản trị rồi thử lại.");
      return;
    }
    await openAccounts();
  };
  $("popup-body").querySelectorAll("[data-reset]").forEach((button) => {
    const account = accounts[Number(button.dataset.reset)];
    button.onclick = () => act("Reset mật khẩu của " + account.login + " về " + RESET_PASSWORD + "?\nNgười dùng phải đổi mật khẩu khi đăng nhập. Cấu hình và lịch sử vẫn giữ.",
      "Đang reset mật khẩu...", () => resetAccount(account));
  });
  $("popup-body").querySelectorAll("[data-remove]").forEach((button) => {
    const account = accounts[Number(button.dataset.remove)];
    button.onclick = () => act("Xóa tài khoản " + account.login + " (" + account.display + ")?\nCấu hình, lịch sử và khoản theo dõi bị xóa hết. Không khôi phục được.",
      "Đang xóa tài khoản...", () => deleteAccount(account));
  });
}

function showMainTab(name) {
  $("claim-tab").classList.toggle("hidden", name !== "claim");
  $("ot-tab").classList.toggle("hidden", name !== "ot");
  $("track-tab").classList.toggle("hidden", name !== "track");
  $("tab-claim").classList.toggle("active", name === "claim");
  $("tab-ot").classList.toggle("active", name === "ot");
  $("tab-track").classList.toggle("active", name === "track");
  if (name !== "track") return;
  renderTracking();
  refreshTracking();
}

function moneyText(value) {
  return formatMoney(value) || "0";
}

function itemDueText(item) {
  return item.kind === "ot"
    ? ((item.lines || []).reduce((sum, line) => sum + (Number(line.hours) || 0), 0) + " giờ")
    : moneyText(item.due_amount);
}

function itemReceivedText(item) {
  return item.kind === "ot" ? (otReceivedHours(item) + " giờ") : moneyText(jobReceived(item));
}

function itemWaitingText(item) {
  return item.kind === "ot" ? (otWaitingHours(item) + " giờ") : moneyText(jobWaiting(item));
}

function statusText(item) {
  if (item.status === "paid") return "Đã nhận đủ";
  if (item.status === "closed") return "Đã đóng";
  if (isOverdue(item, new Date())) return "Quá hạn";
  return "Chờ nhận";
}

function renderTracking() {
  const view = $("track-view").value;
  const today = new Date();
  const totals = waitingTotals(state.tracking);
  $("track-total-job").textContent = "Job chờ nhận: " + moneyText(totals.job);
  $("track-total-ot").textContent = "OT chờ nhận: " + totals.ot + " giờ";
  $("track-total-job").classList.toggle("track-hot", totals.job > 0);
  $("track-total-ot").classList.toggle("track-hot", totals.ot > 0);
  const rows = viewItems(state.tracking, view, today);
  $("track-empty").classList.toggle("hidden", rows.length > 0);
  $("track-log").textContent = state.trackingError || "";
  $("track-rows").innerHTML = rows.map((item) => {
    const index = state.tracking.indexOf(item);
    const overdue = isOverdue(item, today) ? "overdue" : "";
    const action = item.status === "open" ? "<button type='button' class='btn-run' data-receipt='" + index + "'>Ghi nhận</button> <button type='button' class='btn-danger' data-remove='" + index + "'>Xóa</button>" : "";
    return "<tr class='" + overdue + "'><td data-label='Loại'>" + (item.kind === "ot" ? "OT" : "Job") + "</td><td data-label='Ngày xuất'>" + exportedDay(item.exported_at) +
      "</td><td data-label='Khoản'><button type='button' class='btn-accent' data-detail='" + index + "'>" + (item.label || "") + "</button></td><td data-label='Phải thu'>" +
      itemDueText(item) + "</td><td data-label='Đã nhận'>" + itemReceivedText(item) + "</td><td data-label='Còn chờ'>" + itemWaitingText(item) + "</td><td data-label='Ngày dự kiến'>" +
      (item.expected_date || "") + "</td><td data-label='Trạng thái'><span>" + statusText(item) + "<br>" + closeNote(item) + "</span></td><td>" + action + "</td></tr>";
  }).join("");
  $("track-rows").querySelectorAll("[data-detail]").forEach((button) => {
    button.onclick = () => showTrackDetail(Number(button.dataset.detail));
  });
  $("track-rows").querySelectorAll("[data-receipt]").forEach((button) => {
    button.onclick = () => openReceipt(Number(button.dataset.receipt));
  });
  $("track-rows").querySelectorAll("[data-remove]").forEach((button) => {
    button.onclick = () => removeTracked(state.tracking[Number(button.dataset.remove)]);
  });
}

async function removeTracked(item) {
  const received = (item.receipts || []).length ? "\nKhoản này đã nhận " + itemReceivedText(item) + ", phần ghi nhận đó cũng bị xóa." : "";
  if (!confirm("Xóa khoản chờ nhận này?\n" + (item.label || "") + "\nCòn chờ: " + itemWaitingText(item) + received + "\nKhông khôi phục được.")) return;
  const ok = await withProcessing("Đang xóa khoản...", () => persistTracking((saved) => saved.filter((entry) => entry.id !== item.id)));
  renderTracking();
  if (!ok) alert("Chưa xóa được. Kiểm tra mạng rồi thử lại.");
}

function openHistory(title, key, save, pick) {
  const items = state[key] || [];
  showPopup(title, items.map((item, index) => "<div class='row history-row'><button type='button' data-pick='" + index + "'>" + escapeHtml(item.label)
    + "</button><button type='button' class='btn-danger' data-remove='" + index + "'>Xóa</button></div>").join("") || "<p>Chưa có lịch sử.</p>");
  $("popup-body").querySelectorAll("[data-pick]").forEach((button) => {
    button.onclick = () => {
      pick(items[Number(button.dataset.pick)]);
      hidePopup();
    };
  });
  $("popup-body").querySelectorAll("[data-remove]").forEach((button) => {
    button.onclick = async () => {
      const item = items[Number(button.dataset.remove)];
      if (!confirm("Xóa mục này khỏi lịch sử?\n" + item.label + "\nFile đã xuất trên máy không bị xóa. Không khôi phục được mục này.")) return;
      const next = items.filter((entry) => entry !== item);
      try {
        await withProcessing("Đang xóa lịch sử...", () => save(state.user.uid, next));
      } catch {
        alert("Chưa xóa được. Kiểm tra mạng rồi thử lại.");
        return;
      }
      state[key] = next;
      openHistory(title, key, save, pick);
    };
  });
}

function showTrackDetail(index) {
  const item = state.tracking[index];
  if (!item) return;
  let html = "<p>Ngày dự kiến: " + (item.expected_date || "") + "</p><p>" + closeNote(item) + "</p>";
  if (item.reason) html += "<p>Lý do: " + item.reason + (item.reason_note ? " · " + item.reason_note : "") + "</p>";
  if (item.kind === "job") {
    html += "<p>Phải thu " + moneyText(item.due_amount) + ". Đã nhận " + moneyText(jobReceived(item)) + ". Còn chờ " + moneyText(jobWaiting(item)) + ".</p>";
    html += (item.receipts || []).map((receipt) => "<p>Đợt " + receipt.at + ": " + moneyText(receipt.amount) + "</p>").join("") || "<p>Chưa có đợt nhận.</p>";
  } else {
    html += "<table><thead><tr><th>Ngày request</th><th>Description</th><th>Giờ</th><th>Nhận</th></tr></thead><tbody>";
    html += (item.lines || []).map((line) => "<tr><td>" + line.request_date + "</td><td>" + line.description + "</td><td>" + line.hours + "</td><td>" + (line.received ? "Đã nhận" : "Chưa nhận") + "</td></tr>").join("");
    html += "</tbody></table>";
  }
  showPopup("Chi tiết khoản", html);
}

function incompleteFieldsHtml(item) {
  const reasons = REASONS.map((reason) => "<option>" + reason + "</option>").join("");
  return `<div id="receipt-short" class="stack hidden">
    <label class="field">Lý do chưa đủ <select id="receipt-reason" class="w-text"><option value="">Chọn</option>${reasons}</select></label>
    <label id="receipt-note-field" class="field">Ghi chú <input id="receipt-note" class="w-text"></label>
    <label class="field">Chờ nhận thêm
      <select id="receipt-wait" class="w-short"><option value="yes">Có</option><option value="no">Không</option></select>
    </label>
    <label id="receipt-date-field" class="field">Ngày dự kiến nhận <input id="receipt-date" class="w-date" type="date" value="${toIsoDate(item.expected_date || "")}"></label>
  </div>`;
}

function openReceipt(index) {
  const item = state.tracking[index];
  if (!item || item.status !== "open") return;
  const body = item.kind === "job"
    ? `<p>Đã nhận ${moneyText(jobReceived(item))}. Còn chờ ${moneyText(jobWaiting(item))}.</p>
       <label class="field">Ngày nhận <input id="receipt-at" class="w-date" type="date" value="${toIsoDate(todayText())}"></label>
       <label class="field">Số tiền nhận <input id="receipt-amount" class="w-money" inputmode="numeric" value="${moneyText(jobWaiting(item))}"></label>`
    : `<p>Đã nhận ${otReceivedHours(item)} giờ. Còn chờ ${otWaitingHours(item)} giờ.</p>
       <label class="field">Ngày nhận <input id="receipt-at" class="w-date" type="date" value="${toIsoDate(todayText())}"></label>
       ${(item.lines || []).map((line, lineIndex) => line.received ? "" : "<label><input type='checkbox' checked data-line='" + lineIndex + "'> " + line.request_date + " · " + line.description + " · " + line.hours + " giờ</label>").join("")}`;
  showPopup("Ghi đợt nhận", `<div class="stack">${body}${incompleteFieldsHtml(item)}<p id="receipt-error" class="skip"></p><button id="receipt-save" class="btn-run" type="button">Lưu đợt</button></div>`);
  const refresh = () => {
    const short = item.kind === "job"
      ? parseAllowance($("receipt-amount").value) < jobWaiting(item)
      : Boolean($("popup-body").querySelector("[data-line]:not(:checked)"));
    $("receipt-short").classList.toggle("hidden", !short);
    $("receipt-note-field").classList.toggle("hidden", $("receipt-reason").value !== "Khác");
    $("receipt-date-field").classList.toggle("hidden", $("receipt-wait").value !== "yes");
  };
  bindMoneyInput($("receipt-amount"), refresh);
  $("popup-body").querySelectorAll("[data-line], #receipt-reason, #receipt-wait").forEach((input) => { input.onchange = refresh; });
  refresh();
  $("receipt-save").onclick = async () => {
    $("receipt-save").disabled = true;
    try {
      await saveReceipt(item);
    } finally {
      if ($("receipt-save")) $("receipt-save").disabled = false;
    }
  };
}

async function saveReceipt(item) {
  const at = readDateValue("receipt-at");
  const waitMore = $("receipt-wait").value === "yes";
  const payload = {
    at,
    reason: $("receipt-reason").value,
    reason_note: $("receipt-note").value,
    expected_date: readDateValue("receipt-date"),
    wait_more: waitMore,
  };
  let result;
  if (item.kind === "job") {
    payload.amount = parseAllowance($("receipt-amount").value);
    result = applyJobReceipt(item, payload);
  } else {
    payload.line_indexes = [...$("popup-body").querySelectorAll("[data-line]:checked")].map((box) => Number(box.dataset.line));
    result = applyOtReceipt(item, payload);
  }
  if (!result.ok) {
    $("receipt-error").textContent = result.message;
    return;
  }
  if (result.item.status === "closed" && !confirm("Đóng khoản này? Phần chưa nhận sẽ không quay lại chờ nhận.")) return;
  let changedElsewhere = false;
  const ok = await withProcessing("Đang lưu đợt nhận...", () => persistTracking((saved) => {
    const at = saved.findIndex((entry) => entry.id === item.id);
    changedElsewhere = JSON.stringify(saved[at]) !== JSON.stringify(item);
    return changedElsewhere ? saved : saved.with(at, result.item);
  }));
  if (ok && changedElsewhere) {
    hidePopup();
    renderTracking();
    alert("Khoản này vừa được cập nhật trên máy khác, đợt vừa nhập chưa lưu. Xem lại rồi ghi nhận nếu còn thiếu.");
    return;
  }
  if (!ok) {
    $("receipt-error").textContent = "Chưa lưu được theo dõi lên tài khoản.";
    return;
  }
  hidePopup();
  renderTracking();
}

function blankManualDraft() {
  return { date: "", description: "", typeId: "hotel", invoice: "", noInvoice: false, amount: "", tag: "TINH" };
}

function draftFromManual(row) {
  const noInvoice = Boolean(row.noInvoice) || row.invoice === "Không có hóa đơn";
  return {
    date: row.date || "",
    description: row.description || "",
    typeId: manualTypeIdFromAmounts(row.amounts),
    invoice: noInvoice ? "" : (row.invoice || ""),
    noInvoice,
    amount: formatMoney(manualAmountTotal(row)),
    tag: row.tag || "TINH",
  };
}

function readManualDrafts() {
  return [...$("popup-body").querySelectorAll(".manual-row")].map((row) => ({
    date: fromIsoDate(row.querySelector(".man-date").value),
    description: row.querySelector(".man-desc").value,
    typeId: row.querySelector(".man-type").value,
    invoice: row.querySelector(".man-invoice").value,
    noInvoice: row.querySelector(".man-no-invoice").checked,
    amount: parseAllowance(row.querySelector(".man-amount").value),
    amountText: row.querySelector(".man-amount").value,
    tag: row.querySelector(".man-tag").value,
  }));
}

function renderManualPopup(drafts) {
  const typeOptions = (selected) => MANUAL_COST_TYPES.map((item) => "<option value='" + item.id + "'" + (item.id === selected ? " selected" : "") + ">" + item.label + "</option>").join("");
  const tagOptions = (selected) => ["TINH", "HCM", "HN"].map((tag) => "<option" + (tag === selected ? " selected" : "") + ">" + tag + "</option>").join("");
  const rows = drafts.map((draft) => `
    <div class="manual-row">
      <input class="man-date" type="date" value="${escapeHtml(toIsoDate(draft.date))}">
      <input class="man-desc" value="${escapeHtml(draft.description || "")}">
      <select class="man-type">${typeOptions(draft.typeId)}</select>
      <input class="man-invoice" value="${escapeHtml(draft.invoice || "")}" ${draft.noInvoice ? "disabled" : ""}>
      <label class="man-no-invoice-wrap"><input class="man-no-invoice" type="checkbox" ${draft.noInvoice ? "checked" : ""}> Không HĐ</label>
      <input class="man-amount w-money" value="${escapeHtml(draft.amountText || draft.amount || "")}">
      <select class="man-tag">${tagOptions(draft.tag || "TINH")}</select>
      <button type="button" class="btn-danger man-del">−</button>
    </div>`).join("");
  showPopup("Chi phí khác", `
    <div class="stack">
      <div class="manual-head"><span>Ngày</span><span>Nội dung</span><span>Loại</span><span>Số hóa đơn</span><span>Không HĐ</span><span>Số tiền</span><span>Nhóm</span><span></span></div>
      <div id="man-rows">${rows}</div>
      <p id="man-error" class="skip"></p>
      <div class="row">
        <button type="button" class="btn-accent" id="man-add">Thêm dòng</button>
        <button type="button" class="btn-save" id="man-ok">Xác nhận</button>
      </div>
    </div>`);
  $("popup").querySelector(".popup").classList.add("popup-wide");
  $("popup-body").querySelectorAll(".man-amount").forEach((input) => bindMoneyInput(input));
  $("popup-body").querySelectorAll(".manual-row").forEach((row) => {
    const invoice = row.querySelector(".man-invoice");
    const noInvoice = row.querySelector(".man-no-invoice");
    noInvoice.onchange = () => {
      invoice.disabled = noInvoice.checked;
      if (noInvoice.checked) invoice.value = "";
    };
    row.querySelector(".man-del").onclick = () => {
      const next = readManualDrafts().filter((_, index) => index !== [...$("popup-body").querySelectorAll(".manual-row")].indexOf(row));
      renderManualPopup(next.length ? next : [blankManualDraft()]);
    };
  });
  $("man-add").onclick = () => renderManualPopup([...readManualDrafts(), blankManualDraft()]);
  $("man-ok").onclick = () => {
    const draftsNow = readManualDrafts();
    const kept = [];
    for (let index = 0; index < draftsNow.length; index += 1) {
      const draft = draftsNow[index];
      if (manualRowEmpty(draft)) continue;
      const problems = manualRowProblems(draft);
      if (problems.length) {
        $("man-error").textContent = "Dòng " + (index + 1) + ": " + problems[0];
        return;
      }
      const type = manualCostType(draft.typeId);
      kept.push({
        manual: true,
        date: draft.date,
        description: String(draft.description || "").trim(),
        tag: draft.tag || "TINH",
        invoice: manualInvoiceText(draft.noInvoice, draft.invoice),
        noInvoice: Boolean(draft.noInvoice),
        amounts: { [type.column]: draft.amount },
      });
    }
    state.manuals = kept;
    if (!state.preview) state.preview = { groups: {}, logs: [], skips: [] };
    renderPreview();
    hidePopup();
  };
}

function openManualPopup() {
  const drafts = state.manuals.length ? state.manuals.map(draftFromManual) : [blankManualDraft()];
  renderManualPopup(drafts);
}

function bind() {
  $("tab-login").onclick = () => {
    state.authMode = "login";
    $("confirm-wrap").classList.add("hidden");
    $("display-wrap").classList.add("hidden");
    $("auth-submit").textContent = "Đăng nhập";
  };
  $("tab-register").onclick = () => {
    state.authMode = "register";
    $("confirm-wrap").classList.remove("hidden");
    $("display-wrap").classList.remove("hidden");
    $("auth-submit").textContent = "Đăng ký";
  };
  $("auth-submit").onclick = async () => {
    const button = $("auth-submit");
    const registering = state.authMode === "register";
    const login = $("auth-login").value;
    const password = $("auth-password").value;
    const remember = $("auth-remember").checked;
    $("auth-error").textContent = "";
    button.disabled = true;
    try {
      const result = await withProcessing(registering ? "Đang tạo tài khoản..." : "Đang đăng nhập...", () => (registering
        ? registerAccount(login, password, $("auth-confirm").value, remember, $("auth-display").value)
        : loginAccount(login, password, remember)));
      if (!result.ok) {
        $("auth-error").textContent = result.message;
        return;
      }
      state.login = result.login;
      await withProcessing("Đang tải dữ liệu tài khoản...", () => enterApp(result.user));
      $("auth-password").value = "";
      if (result.notRemembered) alert("Đã đăng nhập, nhưng trình duyệt không lưu được phiên này. Lần sau mở trang phải đăng nhập lại.");
    } catch {
      $("auth-error").textContent = "Chưa tải được dữ liệu tài khoản. Kiểm tra mạng rồi thử lại.";
    } finally {
      button.disabled = false;
    }
  };
  $("btn-logout").onclick = async () => {
    if (state.settingsDirty && !confirm("Cấu hình chưa lưu. Đăng xuất?")) return;
    await withProcessing("Đang đăng xuất...", logoutAccount);
  };
  $("change-logout").onclick = () => withProcessing("Đang đăng xuất...", logoutAccount);
  $("change-submit").onclick = async () => {
    const button = $("change-submit");
    button.disabled = true;
    try {
      const problem = await withProcessing("Đang đổi mật khẩu...", () => replaceResetPassword($("change-password").value, $("change-confirm").value));
      $("change-error").textContent = problem;
      if (problem) return;
      $("change-password").value = "";
      $("change-confirm").value = "";
      await withProcessing("Đang tải dữ liệu tài khoản...", () => enterApp(state.user));
    } catch {
      $("change-error").textContent = "Đã đổi mật khẩu nhưng chưa tải được dữ liệu. Tải lại trang rồi đăng nhập bằng mật khẩu mới.";
    } finally {
      button.disabled = false;
    }
  };
  $("btn-admin").onclick = openAccounts;
  $("btn-help").onclick = () => showPopup("Hướng dẫn", `
    <ol>
      <li>Trên điện thoại chỉ dùng tab Theo dõi: bấm Ghi nhận khi đã nhận tiền. Claim Công Tác và Claim OT làm trên máy tính bằng Chrome hoặc Edge.</li>
      <li>Đăng ký hoặc đăng nhập bằng tên và mật khẩu. Tick Ghi nhớ đăng nhập thì lần sau mở trang không phải nhập lại, chỉ nên dùng trên máy của mình. Không tick thì mở lại trang phải đăng nhập lại.</li>
      <li>Quên mật khẩu thì nhờ người quản trị reset. Đăng nhập bằng 12345678 rồi app bắt đặt mật khẩu mới. Tên hiển thị sửa trong Cấu hình (nút bánh răng).</li>
      <li>Mở Cấu hình. Nhập tên tài khoản Windows để có đường dẫn CSA gốc, bấm Chọn CSA gốc rồi Ctrl+V vào ô Folder (app đã copy sẵn đường dẫn). Bấm Chọn nơi lưu để chọn thư mục lưu file xuất. App hiện hai đường dẫn chứa report và OT, sửa được nhưng phải nằm trong nơi lưu. Chọn Template Claim và Template OT để app đọc thông tin và tự điền, hoặc điền tay. File xuất luôn theo mẫu chuẩn của app. Bấm Lưu ở đầu hoặc cuối trang. Nút Xóa setting xóa cấu hình của tài khoản đang đăng nhập, lịch sử vẫn giữ.</li>
      <li>Tab Claim Công Tác: bấm Lấy ngày để đọc ngày claim cuối. Không có ngày cũ thì app chọn ngày đầu tháng này, hoặc đầu tháng trước nếu hôm nay trước ngày 5. Bấm Chạy, chọn CSA gốc, app đọc report sau ngày claim cuối. Bấm Chạy lại khi chưa tải lại trang thì có thể quét lại thư mục vừa chọn. Xem trước rồi Xác nhận xuất. Nếu thư mục ngày đã có, app đổi tên thư mục cũ thành tên cũ_backup kèm ngày giờ xuất (ví dụ 20261225_backup202612251753), không xóa.</li>
      <li>Tab Claim OT: nhập ca, xem trước, xuất PDF. Giờ chọn trong danh sách hoặc gõ tay: gõ 10 thành 10:00, 730 thành 07:30. Giờ sai hoặc không theo bước 15 phút thì ô tô đỏ.</li>
      <li>Khi xuất Job hoặc OT, nhập ngày dự kiến nhận. Tab Theo dõi xem Tổng chờ nhận, Quá hạn, Đã nhận. Bấm Ghi nhận: app điền sẵn đủ số tiền còn chờ. Nhận thiếu thì sửa số tiền, app mới hỏi lý do, có chờ nhận thêm không và ngày dự kiến. Claim bị từ chối thì bấm Xóa để bỏ khoản chờ nhận. Nút Lịch sử ở tab Claim Công Tác và Claim OT cũng xóa được từng mục.</li>
      <li>Trong lúc Chạy hoặc xuất, dòng trạng thái hiện đang làm gì. Xong thì hiện kết quả. File đã lưu vào thư mục thì hiện đường dẫn. Excel đã lưu có nút Xem. PDF đã lưu thì Xem và In từ file trong thư mục. Mở thư mục hiện hộp thoại Windows ngay tại thư mục đã lưu, chọn file để mở. Chỉ khi không ghi được thư mục mới bấm Tải.</li>
    </ol>`);
  $("btn-settings").onclick = openSettings;
  $("popup-close").onclick = hidePopup;
  $("tab-claim").onclick = () => showMainTab("claim");
  $("tab-ot").onclick = () => showMainTab("ot");
  $("tab-track").onclick = () => showMainTab("track");
  $("track-view").onchange = renderTracking;
  document.querySelectorAll("input[name=scope]").forEach((radio) => {
    radio.addEventListener("change", applyScopeLock);
  });
  $("btn-run").onclick = scanClaim;
  $("btn-export").onclick = exportClaim;
  $("btn-last-date").onclick = () => withProcessing("Đang tìm ngày claim cuối...", async () => {
    const claimDir = await readyClaimFolder();
    const location = normalizeLocation(state.settings.LOCATION) || "HCM";
    const fallback = formatClaimDate(fallbackClaimDate());
    const missing = [];
    for (const [tag, id, label] of [[location, "city-date", location], ["TINH", "province-date", "tỉnh"]]) {
      const last = (await findClaimDates(claimDir, tag)).pop();
      if (!last) missing.push(label);
      writeDateValue(id, last ? last.slice(6, 8) + "/" + last.slice(4, 6) + "/" + last.slice(0, 4) : fallback);
    }
    if (missing.length) {
      const reason = claimDir ? "Không thấy ngày claim cũ của " : "Chưa đọc được thư mục report, nên chưa có ngày của ";
      setStatus("claim-status", reason + missing.join(" và ") + ". Đã chọn tạm " + fallback + ", sửa lại nếu cần.", "bad");
    } else {
      setStatus("claim-status", "Đã lấy ngày claim cuối.", "ok");
    }
  });
  $("btn-manual").onclick = () => openManualPopup();
  $("btn-attach").onclick = () => {
    showPopup("Đính kèm", `<button id="att-file" type="button" class="btn-accent">Chọn file</button><p class="note">File sẽ gắn vào report của vùng đang chọn ở Chi phí khác, mặc định TINH.</p>`);
    $("att-file").onclick = async () => {
      const files = await pickFiles("attachment", "PDF, ảnh", { "application/pdf": [".pdf"], "image/jpeg": [".jpg", ".jpeg"], "image/png": [".png"] }, true);
      if (!files.length) return;
      for (const file of files) {
        state.attachments.push({ name: file.name, tag: "TINH", bytes: new Uint8Array(await file.arrayBuffer()) });
      }
      hidePopup();
    };
  };
  $("btn-claim-history").onclick = () => openHistory("Lịch sử claim", "claimHistory", saveClaimHistory, (item) => {
    state.preview = { groups: {}, logs: [], skips: [] };
    for (const row of item.rows || []) {
      const tag = row.is_main ? (item.location || "HCM") : "TINH";
      if (!state.preview.groups[tag]) state.preview.groups[tag] = { rows: [], is_tinh: tag === "TINH" };
      state.preview.groups[tag].rows.push(row);
    }
    state.manuals = item.manual || [];
    renderPreview();
  });
  $("btn-ot-add").onclick = () => { state.otForms.push(emptyOtForm()); renderOtForms(); };
  $("btn-ot-preview").onclick = previewOt;
  $("btn-ot-export").onclick = () => exportOt(false);
  $("btn-ot-print").onclick = () => exportOt(true);
  $("btn-ot-history").onclick = () => openHistory("Lịch sử OT", "otHistory", saveOtHistory, (item) => {
    state.otForms = item.forms;
    renderOtForms();
  });
  document.addEventListener("keydown", async (event) => {
    if (event.ctrlKey && event.altKey && event.key.toLowerCase() === "t") {
      event.preventDefault();
      const files = ["index.html", "css/app.css", "js/app.js", "js/claim-logic.js", "js/ot-logic.js", "js/track-logic.js", "js/auth.js", "js/admin.js", "js/store.js"];
      const chunks = [];
      for (const file of files) chunks.push("/* " + file + " */\n" + await (await fetch(file)).text());
      showPopup("Source app web", "<pre class='source'></pre>");
      $("popup-body").querySelector("pre").textContent = chunks.join("\n\n");
    }
  });
}

document.addEventListener("visibilitychange", () => {
  if (!document.hidden) refreshTracking();
});

async function boot() {
  if (!supportsFolders()) {
    document.body.classList.add("track-only");
    const note = (isPhone() ? "Trên điện thoại" : "Trình duyệt này") + " chỉ xem và cập nhật được phần Theo dõi. Claim Công Tác và Claim OT làm trên máy tính bằng Chrome hoặc Edge.";
    document.querySelectorAll(".track-only-note").forEach((line) => { line.textContent = note; });
  }
  bind();
  warmDatabase();
  if (hasRememberedLogin()) {
    $("auth-submit").disabled = true;
    try {
      await withProcessing("Đang mở lại phiên đăng nhập...", async () => {
        const session = await restoredSession;
        if (!session) return;
        state.login = "";
        await enterApp(session.user);
      });
    } catch {
      $("auth-error").textContent = "Chưa tải được dữ liệu tài khoản. Kiểm tra mạng rồi đăng nhập lại.";
    } finally {
      $("auth-submit").disabled = false;
    }
  }
  await restoredSession.catch(() => null);
  watchAuth(async (user) => {
    if (user) return;
    hidePopup();
    $("change-screen").classList.add("hidden");
    $("app-screen").classList.add("hidden");
    $("auth-screen").classList.remove("hidden");
    state.user = null;
  });
}

boot();
