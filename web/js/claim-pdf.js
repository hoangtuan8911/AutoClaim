import { textFromPdfItems } from "./claim-logic.js";

export async function extractPdfText(bytes) {
  const pdfjs = window.pdfjsLib;
  if (!pdfjs) throw new Error("Thiếu pdf.js.");
  const source = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
  const doc = await pdfjs.getDocument({ data: source.slice() }).promise;
  const page = await doc.getPage(1);
  const content = await page.getTextContent();
  return textFromPdfItems(content.items);
}

async function imageToA4Pdf(bytes, mime) {
  const blob = new Blob([bytes], { type: mime || "image/jpeg" });
  const bitmap = await createImageBitmap(blob);
  const pageW = 595.28;
  const pageH = 841.89;
  const margin = 28;
  const scale = Math.min((pageW - margin * 2) / bitmap.width, (pageH - margin * 2) / bitmap.height);
  const drawW = bitmap.width * scale;
  const drawH = bitmap.height * scale;
  const canvas = document.createElement("canvas");
  canvas.width = bitmap.width;
  canvas.height = bitmap.height;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#fff";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(bitmap, 0, 0);
  const jpg = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.92));
  const jpgBytes = new Uint8Array(await jpg.arrayBuffer());
  const pdf = await window.PDFLib.PDFDocument.create();
  const image = await pdf.embedJpg(jpgBytes);
  const page = pdf.addPage([pageW, pageH]);
  page.drawImage(image, {
    x: (pageW - drawW) / 2,
    y: (pageH - drawH) / 2,
    width: drawW,
    height: drawH,
  });
  return pdf.save();
}

export async function buildReportPdf(rows, attachments) {
  const PDFDocument = window.PDFLib.PDFDocument;
  const out = await PDFDocument.create();
  const sorted = [...(rows || [])].filter((row) => row.bytes).sort((a, b) => {
    const da = a.date.split("/").reverse().join("");
    const db = b.date.split("/").reverse().join("");
    return da.localeCompare(db);
  });
  for (const row of sorted) {
    const src = await PDFDocument.load(row.bytes, { ignoreEncryption: true });
    const pages = await out.copyPages(src, [0]);
    pages.forEach((page) => out.addPage(page));
  }
  for (const item of attachments || []) {
    const name = String(item.name || "").toLowerCase();
    if (name.endsWith(".pdf")) {
      const src = await PDFDocument.load(item.bytes, { ignoreEncryption: true });
      const pages = await out.copyPages(src, src.getPageIndices());
      pages.forEach((page) => out.addPage(page));
    } else if (/\.(jpg|jpeg|png)$/.test(name)) {
      const imagePdf = await imageToA4Pdf(item.bytes, name.endsWith(".png") ? "image/png" : "image/jpeg");
      const src = await PDFDocument.load(imagePdf);
      const pages = await out.copyPages(src, [0]);
      pages.forEach((page) => out.addPage(page));
    }
  }
  if (out.getPageCount() === 0) return null;
  return out.save();
}
