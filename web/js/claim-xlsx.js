import { CLAIM_SHEET, STAFF_PREFIX, ACCOUNT_PREFIX, BANK_PREFIX, BRANCH_PREFIX, formatStaffName, parseClaimDate } from "./claim-logic.js";
import { loadZip, xmlDoc, xmlText, localName, childrenByName, allByName } from "./zip-xml.js";

function colRow(ref) {
  const match = /^([A-Z]+)(\d+)$/.exec(ref || "");
  if (!match) return null;
  let col = 0;
  for (const ch of match[1]) col = col * 26 + (ch.charCodeAt(0) - 64);
  return { col, row: Number(match[2]), colName: match[1] };
}

function cellRef(col, row) {
  let name = "";
  let n = col;
  while (n > 0) {
    const rem = (n - 1) % 26;
    name = String.fromCharCode(65 + rem) + name;
    n = Math.floor((n - 1) / 26);
  }
  return name + row;
}

async function sheetPathForClaim(zip) {
  const workbook = xmlDoc(await zip.file("xl/workbook.xml").async("string"));
  const rels = xmlDoc(await zip.file("xl/_rels/workbook.xml.rels").async("string"));
  const sheets = allByName(workbook, "sheet");
  const claim = sheets.find((sheet) => sheet.getAttribute("name") === CLAIM_SHEET);
  if (!claim) return null;
  const rid = claim.getAttribute("r:id") || claim.getAttributeNS("http://schemas.openxmlformats.org/officeDocument/2006/relationships", "id");
  const rel = allByName(rels, "Relationship").find((item) => item.getAttribute("Id") === rid);
  if (!rel) return null;
  const target = rel.getAttribute("Target").replace(/^\//, "");
  return target.startsWith("xl/") ? target : "xl/" + target;
}

async function sharedStrings(zip) {
  const file = zip.file("xl/sharedStrings.xml");
  if (!file) return [];
  const doc = xmlDoc(await file.async("string"));
  return allByName(doc, "si").map((si) => allByName(si, "t").map((t) => t.textContent || "").join(""));
}

function cellValue(cell, strings) {
  const type = cell.getAttribute("t");
  if (type === "s") {
    const v = childrenByName(cell, "v")[0];
    return v ? strings[Number(v.textContent)] || "" : "";
  }
  if (type === "inlineStr") {
    return allByName(cell, "t").map((t) => t.textContent || "").join("");
  }
  const v = childrenByName(cell, "v")[0];
  return v ? v.textContent || "" : "";
}

function setInline(cell, text) {
  while (cell.firstChild) cell.removeChild(cell.firstChild);
  cell.setAttribute("t", "inlineStr");
  const is = cell.ownerDocument.createElementNS(cell.namespaceURI, "is");
  const t = cell.ownerDocument.createElementNS(cell.namespaceURI, "t");
  t.textContent = text == null ? "" : String(text);
  is.appendChild(t);
  cell.appendChild(is);
}

function setNumber(cell, value) {
  while (cell.firstChild) cell.removeChild(cell.firstChild);
  cell.removeAttribute("t");
  const v = cell.ownerDocument.createElementNS(cell.namespaceURI, "v");
  v.textContent = String(value);
  cell.appendChild(v);
}

function ensureCell(sheetData, rowNumber, colNumber, ns) {
  let row = childrenByName(sheetData, "row").find((item) => Number(item.getAttribute("r")) === rowNumber);
  if (!row) {
    row = sheetData.ownerDocument.createElementNS(ns, "row");
    row.setAttribute("r", String(rowNumber));
    sheetData.appendChild(row);
  }
  const ref = cellRef(colNumber, rowNumber);
  let cell = childrenByName(row, "c").find((item) => item.getAttribute("r") === ref);
  if (!cell) {
    cell = row.ownerDocument.createElementNS(ns, "c");
    cell.setAttribute("r", ref);
    row.appendChild(cell);
  }
  return cell;
}

function findCell(sheetData, rowNumber, colNumber) {
  const row = childrenByName(sheetData, "row").find((item) => Number(item.getAttribute("r")) === rowNumber);
  if (!row) return null;
  const ref = cellRef(colNumber, rowNumber);
  return childrenByName(row, "c").find((item) => item.getAttribute("r") === ref) || null;
}

async function claimSheetDoc(bytes) {
  const zip = await loadZip(bytes);
  const sheetPath = await sheetPathForClaim(zip);
  if (!sheetPath) return null;
  const strings = await sharedStrings(zip);
  const sheetDoc = xmlDoc(await zip.file(sheetPath).async("string"));
  const sheetData = allByName(sheetDoc, "sheetData")[0];
  return { sheetData, strings };
}

export async function workbookHasClaimSheet(bytes) {
  try {
    const zip = await loadZip(bytes);
    return Boolean(await sheetPathForClaim(zip));
  } catch {
    return false;
  }
}

export async function claimAmountColumns(bytes) {
  const sheet = await claimSheetDoc(bytes);
  if (!sheet) return [];
  const headers = {};
  for (let col = 1; col <= 15; col += 1) {
    const cell = findCell(sheet.sheetData, 10, col);
    headers[col] = cell ? cellValue(cell, sheet.strings).replace(/\s+/g, " ").trim() : "";
  }
  let totalCol = 10;
  for (const [col, label] of Object.entries(headers)) {
    if (label.toLowerCase().startsWith("total")) {
      totalCol = Number(col);
      break;
    }
  }
  const amounts = [];
  for (let col = 4; col < totalCol; col += 1) {
    if (headers[col]) amounts.push({ column: col, label: headers[col] });
  }
  return amounts;
}

export async function claimSheetValue(bytes, rowNumber, colNumber) {
  const sheet = await claimSheetDoc(bytes);
  if (!sheet) return "";
  const cell = findCell(sheet.sheetData, rowNumber, colNumber);
  return cell ? cellValue(cell, sheet.strings) : "";
}

export async function fillClaimWorkbook(templateBytes, settings, rows, isTinh, allowance) {
  const zip = await loadZip(templateBytes);
  const sheetPath = await sheetPathForClaim(zip);
  if (!sheetPath) throw new Error("File template không có sheet " + CLAIM_SHEET + ".");
  const strings = await sharedStrings(zip);
  const sheetDoc = xmlDoc(await zip.file(sheetPath).async("string"));
  const sheetData = allByName(sheetDoc, "sheetData")[0];
  const ns = sheetData.namespaceURI;

  setInline(ensureCell(sheetData, 4, 1, ns), STAFF_PREFIX + formatStaffName(settings.STAFF_NAME_VI, settings.STAFF_NAME_EN));
  const code = String(settings.EMP_CODE || "").trim();
  if (/^\d+$/.test(code)) setNumber(ensureCell(sheetData, 4, 4, ns), code);
  else setInline(ensureCell(sheetData, 4, 4, ns), code);
  setInline(ensureCell(sheetData, 6, 1, ns), ACCOUNT_PREFIX + String(settings.ACCOUNT || "").trim());
  setInline(ensureCell(sheetData, 7, 1, ns), BANK_PREFIX + String(settings.BANK || "").trim());
  setInline(ensureCell(sheetData, 8, 1, ns), BRANCH_PREFIX + String(settings.BRANCH || "").trim());

  const scanned = rows.filter((item) => !item.manual).sort((a, b) => parseClaimDate(a.date) - parseClaimDate(b.date));
  const extras = rows.filter((item) => item.manual);
  const sorted = [...scanned, ...extras];
  sorted.forEach((item, index) => {
    const row = 13 + index;
    setInline(ensureCell(sheetData, row, 1, ns), item.date || "");
    if (item.manual) {
      setInline(ensureCell(sheetData, row, 2, ns), item.description || "");
      if (item.invoice) setInline(ensureCell(sheetData, row, 3, ns), item.invoice);
      for (const [column, number] of Object.entries(item.amounts || {})) {
        setNumber(ensureCell(sheetData, row, Number(column), ns), number);
      }
    } else {
      const desc = isTinh ? (item.company + " - " + item.state) : item.company;
      setInline(ensureCell(sheetData, row, 2, ns), desc || "");
      if (item.company !== "N/A") {
        setNumber(ensureCell(sheetData, row, 4, ns), item.allowance == null ? allowance : item.allowance);
      }
    }
  });

  zip.file(sheetPath, xmlText(sheetDoc));
  return zip.generateAsync({ type: "uint8array" });
}

export async function claimSheetHasMedia(bytes) {
  const zip = await loadZip(bytes);
  return Object.keys(zip.files).some((name) => name.startsWith("xl/media/"));
}
