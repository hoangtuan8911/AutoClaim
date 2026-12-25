import { loadZip, xmlDoc, xmlText, localName, childrenByName, allByName } from "./zip-xml.js";
import { formatDate } from "./ot-logic.js";

const LABELS = {
  "request by": "request_by",
  position: "position",
  department: "department",
  "request to (line manager)": "manager",
  "request date": "request_date",
  "reason for request (details)": "reason",
};

function cellText(cell) {
  return allByName(cell, "t").map((node) => node.textContent || "").join("").replace(/\s+/g, " ").trim();
}

const VALUE_COLOR = "0070C0";
const CELL_PROPS_AFTER_BORDERS = ["shd", "noWrap", "tcMar", "textDirection", "tcFitText", "vAlign", "hideMark"];

function wordElement(parent, name, attributes = {}) {
  const node = parent.ownerDocument.createElementNS(parent.namespaceURI, "w:" + name);
  for (const [key, value] of Object.entries(attributes)) node.setAttributeNS(parent.namespaceURI, "w:" + key, value);
  return node;
}

// The template mixes fonts and sizes between cells, so every written cell gets one run in one style.
function setCellText(cell, text, color = VALUE_COLOR) {
  const [first, ...extra] = childrenByName(cell, "p");
  if (!first) return;
  for (const paragraph of extra) cell.removeChild(paragraph);
  for (const run of childrenByName(first, "r")) first.removeChild(run);
  const style = wordElement(first, "rPr");
  style.appendChild(wordElement(first, "rFonts", { ascii: "Arial", hAnsi: "Arial", eastAsia: "Arial", cs: "Arial" }));
  if (color) style.appendChild(wordElement(first, "color", { val: color }));
  style.appendChild(wordElement(first, "spacing", { val: "1" }));
  style.appendChild(wordElement(first, "sz", { val: "20" }));
  style.appendChild(wordElement(first, "szCs", { val: "20" }));
  const run = wordElement(first, "r");
  const textNode = wordElement(first, "t");
  textNode.textContent = text == null ? "" : String(text);
  run.appendChild(style);
  run.appendChild(textNode);
  first.appendChild(run);
}

// The template table has no borders: Word only shows its gridlines on screen, and a PDF shows none.
// The form is open on its outer left, right and bottom sides.
function drawCellBorders(rows) {
  const firstRow = rows.findIndex((row) => rowCells(row).some(cellText));
  const lastRow = rows[rows.length - 1];
  for (const row of rows.slice(Math.max(0, firstRow))) {
    const cells = rowCells(row);
    for (const cell of cells) {
      let props = childrenByName(cell, "tcPr")[0];
      if (!props) {
        props = wordElement(cell, "tcPr");
        cell.insertBefore(props, cell.firstChild);
      }
      for (const old of childrenByName(props, "tcBorders")) props.removeChild(old);
      const borders = wordElement(cell, "tcBorders");
      for (const side of ["top", "left", "bottom", "right"]) {
        const outer = (side === "left" && cell === cells[0]) || (side === "right" && cell === cells[cells.length - 1])
          || (side === "bottom" && row === lastRow);
        borders.appendChild(wordElement(cell, side, outer ? { val: "nil" } : { val: "single", sz: "4", space: "0", color: "000000" }));
      }
      const next = [...props.childNodes].find((node) => CELL_PROPS_AFTER_BORDERS.includes(localName(node)));
      props.insertBefore(borders, next || null);
    }
  }
}

function rowCells(row) {
  return childrenByName(row, "tc");
}

function isTimeHeader(texts) {
  const words = texts.map((item) => item.trim()).filter(Boolean);
  return words.length > 0 && words.every((word) => word === "Date" || word === "Time") && words.includes("Date") && words.includes("Time");
}

function valueCells(cells, texts) {
  if (cells.length >= 5 && !String(texts[0] || "").trim()) return cells.slice(1, 5);
  if (cells.length >= 4) return cells.slice(-4);
  return [];
}

function writeFromTo(cells, texts, fromDate, toDate) {
  cells.forEach((cell, index) => {
    const lowered = String(texts[index] || "").toLowerCase();
    if (lowered.startsWith("from")) setCellText(cell, "From: " + fromDate, "");
    if (lowered.startsWith("to")) setCellText(cell, "To: " + toDate, "");
  });
}

function writeBreak(cells, texts, breakTime) {
  let target = null;
  cells.forEach((cell, index) => {
    if (index === 0) return;
    if (/\d{1,2}:\d{2}/.test(texts[index] || "") && !target) target = cell;
  });
  if (!target && cells.length >= 3) target = cells[2];
  else if (!target && cells.length >= 2) target = cells[1];
  cells.forEach((cell, index) => {
    if (index === 0) return;
    setCellText(cell, cell === target ? breakTime : "");
  });
}

function writeTimeRows(slots, rows) {
  if (rows.length > slots.length) throw new Error("Form chỉ chứa 4 dòng giờ.");
  slots.forEach((cells, index) => {
    if (cells.length < 4) return;
    const span = rows[index];
    const texts = span
      ? [
          formatDate(span.start),
          String(span.start.getHours()).padStart(2, "0") + ":" + String(span.start.getMinutes()).padStart(2, "0"),
          formatDate(span.end),
          String(span.end.getHours()).padStart(2, "0") + ":" + String(span.end.getMinutes()).padStart(2, "0"),
        ]
      : ["", "", "", ""];
    cells.forEach((cell, cellIndex) => setCellText(cell, texts[cellIndex] || ""));
  });
}

export async function readOtTemplateFields(bytes) {
  const zip = await loadZip(bytes);
  const doc = xmlDoc(await zip.file("word/document.xml").async("string"));
  const found = {};
  for (const row of allByName(doc, "tr")) {
    const cells = rowCells(row);
    if (cells.length < 2) continue;
    const key = LABELS[cellText(cells[0]).toLowerCase()];
    if (key && !found[key]) found[key] = cellText(cells[cells.length - 1]);
  }
  return {
    OT_REQUEST_BY: found.request_by || "",
    OT_POSITION: found.position || "",
    OT_DEPARTMENT: found.department || "",
    OT_MANAGER: found.manager || "",
  };
}

export async function otTemplateIssue(bytes) {
  if (!bytes) return "Chưa có mẫu OT Form.docx.";
  try {
    const zip = await loadZip(bytes);
    const file = zip.file("word/document.xml");
    if (!file) return "File mẫu không đúng OT Form.docx.";
    const text = allByName(xmlDoc(await file.async("string")), "t").map((node) => node.textContent || "").join("");
    if (!text.includes("General Information") || !text.includes("Break time")) {
      return "File mẫu không đúng OT Form.docx.";
    }
    return "";
  } catch {
    return "File mẫu không đúng OT Form.docx.";
  }
}

export async function fillOtDocx(templateBytes, otFile, person, reason, breakTime) {
  const issue = await otTemplateIssue(templateBytes);
  if (issue) throw new Error(issue);
  if ((otFile.rows || []).length > 4) throw new Error("Form chỉ chứa 4 dòng giờ.");
  const zip = await loadZip(templateBytes);
  const doc = xmlDoc(await zip.file("word/document.xml").async("string"));
  const table = allByName(doc, "tbl")[0];
  if (!table) throw new Error("File mẫu không đúng OT Form.docx.");
  const fields = {
    request_by: person.request_by || "",
    position: person.position || "",
    department: person.department || "",
    manager: person.manager || "",
    request_date: otFile.request_date || formatDate(otFile.day),
    reason: reason || "",
  };
  let section = null;
  const slots = { estimated: [], actual: [] };
  let breakRow = null;
  const rows = childrenByName(table, "tr");
  for (const row of rows) {
    const cells = rowCells(row);
    const texts = cells.map(cellText);
    const label = texts[0] || "";
    const key = LABELS[label.toLowerCase()];
    if (key && cells.length >= 2) {
      setCellText(cells[cells.length - 1], fields[key]);
      continue;
    }
    if (label.toLowerCase().startsWith("estimated overtime")) {
      section = "estimated";
      writeFromTo(cells, texts, otFile.from_date, otFile.to_date);
      continue;
    }
    if (label.toLowerCase().startsWith("actual overtime")) {
      section = "actual";
      writeFromTo(cells, texts, otFile.from_date, otFile.to_date);
      continue;
    }
    if (label.toLowerCase().startsWith("break time")) {
      breakRow = { cells, texts };
      continue;
    }
    if (isTimeHeader(texts)) continue;
    if (section && label === "" && cells.length >= 4) slots[section].push(row);
  }
  if (!breakRow || !slots.estimated.length || !slots.actual.length) {
    throw new Error("File mẫu không đúng OT Form.docx.");
  }
  writeTimeRows(slots.estimated.map((row) => valueCells(rowCells(row), rowCells(row).map(cellText))), otFile.rows);
  writeTimeRows(slots.actual.map((row) => valueCells(rowCells(row), rowCells(row).map(cellText))), otFile.rows);
  writeBreak(breakRow.cells, breakRow.texts, breakTime || "01:00");
  drawCellBorders(rows);

  for (const paragraph of allByName(doc, "p")) {
    const text = allByName(paragraph, "t").map((node) => node.textContent || "").join("");
    if (text.includes("Please replace blue text") || text.includes("Please refer to the MTVN guideline")) {
      if (paragraph.parentNode) paragraph.parentNode.removeChild(paragraph);
    }
  }

  zip.file("word/document.xml", xmlText(doc));
  return zip.generateAsync({ type: "uint8array" });
}

export async function docxPlainText(bytes) {
  const zip = await loadZip(bytes);
  const doc = xmlDoc(await zip.file("word/document.xml").async("string"));
  return allByName(doc, "t").map((node) => node.textContent || "").join("");
}
