import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { extractPdfText } from "../../web/js/claim-pdf.js";

function detachLikePdfJs(data) {
  const view = data instanceof Uint8Array ? data : new Uint8Array(data);
  structuredClone(view.buffer, { transfer: [view.buffer] });
}

describe("claim pdf bytes", () => {
  it("keeps original PDF bytes after reading text", async () => {
    const original = new Uint8Array(readFileSync("TINH/20261208/Report_TINH.pdf"));
    const bytes = original.slice();
    window.pdfjsLib = {
      getDocument({ data }) {
        detachLikePdfJs(data);
        return {
          promise: Promise.resolve({
            getPage: async () => ({
              getTextContent: async () => ({
                items: [{ str: "Service Date", transform: [1, 0, 0, 1, 0, 10] }],
              }),
            }),
          }),
        };
      },
    };

    const text = await extractPdfText(bytes);
    expect(text).toContain("Service Date");
    expect(bytes.length).toBe(original.length);
    expect(String.fromCharCode(...bytes.slice(0, 5))).toBe("%PDF-");
  });
});
