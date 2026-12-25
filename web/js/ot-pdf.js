import { convert } from "../vendor/libreoffice-wasm/libreoffice.js";

export async function convertDocxToPdf(docxBytes) {
  const bytes = docxBytes instanceof Uint8Array ? docxBytes : new Uint8Array(docxBytes);
  const [pdf] = await convert([{ name: "ot-form.docx", bytes }], "pdf");
  if (!pdf || !pdf.bytes) throw new Error("Không chuyển được DOCX sang PDF.");
  return pdf.bytes instanceof Uint8Array ? pdf.bytes : new Uint8Array(pdf.bytes);
}

export function pdfLooksValid(bytes) {
  if (!bytes || bytes.length < 5) return false;
  const head = String.fromCharCode(...bytes.slice(0, 5));
  return head === "%PDF-";
}
