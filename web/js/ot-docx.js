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

function setCellText(cell, text) {
  const paragraphs = childrenByName(cell, "p");
  const first = paragraphs[0];
  if (!first) return;
  const runs = childrenByName(first, "r");
  let textNode = null;
  for (const run of runs) {
    const nodes = childrenByName(run, "t");
    if (nodes.length && !textNode) textNode = nodes[0];
    for (const node of nodes) node.textContent = "";
  }
  if (!textNode) {
    const run = first.ownerDocument.createElementNS(first.namespaceURI, "r");
    textNode = first.ownerDocument.createElementNS(first.namespaceURI, "t");
    run.appendChild(textNode);
    first.appendChild(run);
  }
  textNode.textContent = text == null ? "" : String(text);
  for (const extra of paragraphs.slice(1)) {
    for (const node of allByName(extra, "t")) node.textContent = "";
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
    if (lowered.startsWith("from")) setCellText(cell, "From: " + fromDate);
    if (lowered.startsWith("to")) setCellText(cell, "To: " + toDate);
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
  const text = allByName(xmlDoc(await zip.file("word/document.xml").async("string")), "t").map((node) => node.textContent || "").join("").replace(/\s+/g, " ");
  const grab = (label, next) => {
    const match = new RegExp(label + "\\s*(.*?)\\s*" + next).exec(text);
    return match ? match[1].trim() : "";
  };
  return {
    OT_REQUEST_BY: grab("Request by", "Position"),
    OT_POSITION: grab("Position", "Department"),
    OT_DEPARTMENT: grab("Department", "Manager|Request date|Date"),
    OT_MANAGER: grab("Manager", "Request date|Date|Reason"),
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
