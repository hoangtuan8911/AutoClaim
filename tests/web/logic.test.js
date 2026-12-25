import JSZip from "jszip";
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import {
  registerProblems, isCandidatePdf, scanCutoffDate, shouldReadClaimPdf, extractPdfDataFromText, collectRows,
  chooseSaveMode, rememberClaimExport, textFromPdfItems, sortClaimRows, previewGroups,
  rowsForExport, manualAmountTotal, previewRowsForTag,
  manualCostType, manualInvoiceText, manualRowEmpty, manualRowProblems, manualTypeIdFromAmounts, claimExcelName, claimPdfName,
  csaLinkPath, csaLinkBat, jobPathFromOutput, defaultSettings, backupFolderName, minuteStamp, fieldsFromClaimTemplate,
  looksLikeClaimFolder, reportSavePath, csaSourcePath, isCsaDestPath,
  csaRelativePath, csaFilesToScan, serviceDateRecord, knownOldReport, relativeParts, rebasePath, savePaths, savePathProblem, fallbackClaimDate, formatClaimDate as claimDateText,
} from "../../web/js/claim-logic.js";
import {
  calculate, buildReason, clockIssue, TIME_CHOICES, endDateForCount, rememberOtExport, parseDate,
  batchFiles, exportBlockMessage, addHoliday, removeHoliday, holidayColumns,
} from "../../web/js/ot-logic.js";
import { workbookHasClaimSheet, fillClaimWorkbook, claimSheetHasMedia, claimAmountColumns, claimSheetValue, claimSheetFormula } from "../../web/js/claim-xlsx.js";
import { fillOtDocx, docxPlainText, otTemplateIssue, readOtTemplateFields } from "../../web/js/ot-docx.js";

const HOLIDAYS = [
  parseDate("01/01/2026"), parseDate("16/02/2026"), parseDate("17/02/2026"),
  parseDate("18/02/2026"), parseDate("19/02/2026"), parseDate("20/02/2026"),
  parseDate("27/04/2026"), parseDate("30/04/2026"), parseDate("01/05/2026"),
  parseDate("01/09/2026"), parseDate("02/09/2026"),
];

function dt(text) {
  const [date, time] = text.split(" ");
  const [d, m, y] = date.split("/").map(Number);
  const [hh, mm] = time.split(":").map(Number);
  return new Date(y, m - 1, d, hh, mm);
}

function rowsOf(plan) {
  return plan.files.flatMap((file) => file.rows.map((span) => [span.start, span.end]));
}

describe("auth helpers", () => {
  it("TW05 password shorter than 8", () => {
    expect(registerProblems("nick", "1234567", "1234567").join(" ")).toMatch(/8/);
  });
  it("TW06 password mismatch", () => {
    expect(registerProblems("nick", "12345678", "12345679").length).toBeGreaterThan(0);
  });
  it("TW04 login compare is case-insensitive via normalize in registerProblems empty check", () => {
    expect(registerProblems("Nick", "12345678", "12345678")).toEqual([]);
  });
});

describe("claim scan", () => {
  it("TW20 skip VT and coverpage", () => {
    expect(isCandidatePdf("VT123.pdf")).toBe(false);
    expect(isCandidatePdf("abc_coverpage.pdf")).toBe(false);
    expect(isCandidatePdf("job.pdf")).toBe(true);
  });

  it("TW21 HCM city", () => {
    const text = "METTLER TOLEDO\nCompany: ABC\nService Date: 08/12/2026\nState/Province: Ho Chi Minh City";
    const parsed = extractPdfDataFromText(text, "a.pdf", "HCM", "dd/mm/yyyy");
    expect(parsed.data.is_main).toBe(true);
    expect(parsed.data.date).toBe("08/12/2026");
  });

  it("TW22 province", () => {
    const text = "METTLER TOLEDO\nCompany: ABC\nService Date: 08/12/2026\nState/Province: Dong Nai";
    const parsed = extractPdfDataFromText(text, "a.pdf", "HCM", "dd/mm/yyyy");
    expect(parsed.data.is_main).toBe(false);
  });

  it("TW23 not Mettler", () => {
    const parsed = extractPdfDataFromText("Company: Other\nService Date: 08/12/2026", "a.pdf", "HCM", "dd/mm/yyyy");
    expect(parsed.skip.short).toBe("Không phải CSA");
  });

  it("TW24 bad date format", () => {
    const parsed = extractPdfDataFromText("METTLER TOLEDO\nService Date: 2026-12-08", "a.pdf", "HCM", "dd/mm/yyyy");
    expect(parsed.skip.short).toBe("Sai format");
  });

  it("skips reading a PDF modified on or before the last claim date", () => {
    const cutoff = scanCutoffDate("1", "HCM", "17/12/2026", "");
    expect(shouldReadClaimPdf(new Date(2025, 6, 17), cutoff)).toBe(false);
    expect(shouldReadClaimPdf(new Date(2026, 11, 17), cutoff)).toBe(false);
    expect(shouldReadClaimPdf(new Date(2026, 11, 18), cutoff)).toBe(true);
  });

  it("uses the earlier last claim date when scanning both scopes", () => {
    const cutoff = scanCutoffDate("3", "HCM", "17/12/2026", "01/12/2026");
    expect(cutoff).toEqual(new Date(2026, 11, 1));
    expect(shouldReadClaimPdf(new Date(2026, 11, 10), cutoff)).toBe(true);
    expect(shouldReadClaimPdf(new Date(2026, 10, 30), cutoff)).toBe(false);
  });

  it("TW25 last claim date excludes same day file", () => {
    const pdfs = [{
      name: "a.pdf",
      created: new Date(2026, 11, 8),
      text: "METTLER TOLEDO\nCompany: ABC\nService Date: 09/12/2026\nState/Province: Ho Chi Minh City",
    }];
    const modes = { HCM: { is_main_target: true, last_date: new Date(2026, 11, 8) } };
    const result = collectRows(pdfs, "HCM", modes, "dd/mm/yyyy");
    expect(Object.keys(result.grouped.HCM)).toHaveLength(0);
  });

  it("TW26 duplicate date prefers province", () => {
    const pdfs = [
      {
        name: "city.pdf",
        created: new Date(2026, 11, 10),
        text: "METTLER TOLEDO\nCompany: CityCo\nService Date: 09/12/2026\nState/Province: Dong Nai",
      },
      {
        name: "tinh.pdf",
        created: new Date(2026, 11, 10),
        text: "METTLER TOLEDO\nCompany: TinhCo\nService Date: 09/12/2026\nState/Province: Binh Duong",
      },
    ];
    const modes = { TINH: { is_main_target: false, last_date: new Date(2026, 11, 1) } };
    const result = collectRows(pdfs, "HCM", modes, "dd/mm/yyyy");
    expect(result.grouped.TINH["09/12/2026"].company).toBe("TinhCo");
    expect(result.skips.some((item) => item.short === "Trùng ngày")).toBe(true);
  });

  it("rebuilds PDF lines from item positions", () => {
    const text = textFromPdfItems([
      { str: "Email:", transform: [1, 0, 0, 1, 326, 495] },
      { str: "State/Province:", transform: [1, 0, 0, 1, 30, 514] },
      { str: "Dong Nai", transform: [1, 0, 0, 1, 116, 514] },
      { str: "Company:", transform: [1, 0, 0, 1, 30, 584] },
      { str: "Công Ty Amos", transform: [1, 0, 0, 1, 117, 584] },
      { str: "METTLER TOLEDO", transform: [1, 0, 0, 1, 266, 86] },
      { str: "Service Date:", transform: [1, 0, 0, 1, 40, 329] },
      { str: "23/12/2026", transform: [1, 0, 0, 1, 116, 329] },
    ]);
    const parsed = extractPdfDataFromText(text, "a.pdf", "HCM", "dd/mm/yyyy");
    expect(parsed.data.company).toBe("Công Ty Amos");
    expect(parsed.data.state).toBe("Dong Nai");
    expect(parsed.data.date).toBe("23/12/2026");
  });

  it("sorts preview rows by service date", () => {
    const pdfs = [
      { name: "b.pdf", created: new Date(2026, 11, 24), text: "METTLER TOLEDO\nCompany: B\nService Date: 23/12/2026\nState/Province: Dong Nai" },
      { name: "a.pdf", created: new Date(2026, 11, 10), text: "METTLER TOLEDO\nCompany: A\nService Date: 04/12/2026\nState/Province: Dong Nai" },
    ];
    const modes = { TINH: { is_main_target: false, last_date: new Date(2026, 11, 1) } };
    const result = previewGroups(pdfs, "HCM", modes, "dd/mm/yyyy");
    expect(result.groups.TINH.rows.map((row) => row.date)).toEqual(["04/12/2026", "23/12/2026"]);
    expect(sortClaimRows([{ date: "23/12/2026" }, { date: "04/12/2026", manual: true }]).map((row) => row.date)).toEqual(["23/12/2026", "04/12/2026"]);
  });
});

describe("other costs", () => {
  it("shows the hotel amount entered on the manual row", () => {
    expect(manualAmountTotal({ manual: true, amounts: { 6: 850000 } })).toBe(850000);
  });

  it("maps expense types to the Excel columns", () => {
    expect(manualCostType("hotel").column).toBe(6);
    expect(manualCostType("entertain").column).toBe(5);
    expect(manualCostType("transport").column).toBe(7);
    expect(manualCostType("other").column).toBe(9);
    expect(manualInvoiceText(true, "")).toBe("");
    expect(manualInvoiceText(false, "12345")).toBe("12345");
    expect(manualRowProblems({ date: "08/12/2026", description: "KS Mường Thanh", typeId: "hotel", amount: 850000, noInvoice: false, invoice: "" })[0]).toMatch(/hóa đơn/);
    expect(manualRowProblems({ date: "08/12/2026", description: "", typeId: "hotel", amount: 850000, noInvoice: true, invoice: "" })[0]).toMatch(/nội dung/);
    expect(manualRowProblems({ date: "08/12/2026", description: "KS Mường Thanh", typeId: "hotel", amount: 850000, noInvoice: true, invoice: "" })).toEqual([]);
    expect(manualRowEmpty({ date: "", description: "", typeId: "hotel", amount: null, noInvoice: false, invoice: "" })).toBe(true);
    expect(manualTypeIdFromAmounts({ 6: 850000 })).toBe("hotel");
    expect(manualTypeIdFromAmounts({ 5: 120000 })).toBe("entertain");
  });

  it("shows the Job folder path and detects claim folders", () => {
    expect(defaultSettings().OUTPUT_DIR).toBe("");
    expect(defaultSettings().SOURCE_DIR).toBe("");
    expect(jobPathFromOutput("")).toBe("");
    expect(jobPathFromOutput("D:\\Documents\\Claim\\ClaimData")).toBe("D:\\Documents\\Claim\\ClaimData");
    expect(backupFolderName("20261217", "20261225", [])).toBe("20261217_backup20261225");
    expect(backupFolderName("20261217", "20261225", ["20261217_backup20261225"])).toBe("20261217_backup20261225_2");
    expect(minuteStamp(new Date(2026, 11, 5, 7, 3))).toBe("202612050703");
    expect(looksLikeClaimFolder("Claim_form", [])).toBe(true);
    expect(looksLikeClaimFolder("Job", ["HCM", "TINH"])).toBe(true);
    expect(looksLikeClaimFolder("Job", ["Claim_form", "CSA"])).toBe(false);
    expect(reportSavePath("D:\\Documents\\Claim\\Job")).toBe("D:\\Documents\\Claim\\Job\\Claim_form");
    expect(reportSavePath("D:\\Documents\\Claim\\Job\\Claim_form")).toBe("D:\\Documents\\Claim\\Job\\Claim_form");
    expect(csaSourcePath("lai-10")).toBe("C:\\Users\\lai-10\\AppData\\Roaming\\Mettler Toledo\\DSM\\GeneratedDocuments\\ServiceAssignments");
    expect(csaSourcePath("")).toBe("");
    expect(isCsaDestPath("D:\\Documents\\Claim\\Job\\CSA")).toBe(true);
    expect(isCsaDestPath("C:\\Users\\lai-10\\AppData\\Roaming\\Mettler Toledo\\DSM\\GeneratedDocuments\\ServiceAssignments")).toBe(false);
    expect(fieldsFromClaimTemplate("Nhân viên/ Staff name:  Lại Hoàng Tuấn (Nick Lai)", "10029065", "Số Tài khoản/Account Number: 123", "Ngân hàng/Bank Name: VCB", "Chi nhánh/Branch: HCM")).toEqual({
      STAFF_NAME_VI: "Lại Hoàng Tuấn",
      STAFF_NAME_EN: "Nick Lai",
      EMP_CODE: "10029065",
      ACCOUNT: "123",
      BANK: "VCB",
      BRANCH: "HCM",
    });
  });

  it("derives the editable save paths from the chosen folder", () => {
    const root = "D:\\Claim\\Job";
    expect(savePaths({ OUTPUT_DIR: "" })).toBe(null);
    expect(savePaths({ OUTPUT_DIR: root + "\\" })).toEqual({ root, report: root + "\\Claim_form", ot: root + "\\OT" });
    expect(savePaths({ OUTPUT_DIR: "Job" }).report).toBe("Job\\Claim_form");
    expect(savePaths({ OUTPUT_DIR: root }, true).report).toBe(root);
    const edited = savePaths({ OUTPUT_DIR: root, REPORT_DIR: root + "\\2026\\Report", OT_OUTPUT_DIR: "E:\\OT" });
    expect(edited.report).toBe(root + "\\2026\\Report");
    expect(edited.ot).toBe(root + "\\OT");
  });

  it("only accepts sub paths inside the chosen folder", () => {
    expect(relativeParts("D:\\Claim\\Job", "d:/claim/job/A/B")).toEqual(["A", "B"]);
    expect(relativeParts("D:\\Claim\\Job", "D:\\Claim\\Job2")).toBe(null);
    expect(relativeParts("D:\\Claim\\Job", "D:\\Claim\\Job\\..\\X")).toBe(null);
    expect(relativeParts("", "Job")).toBe(null);
    expect(rebasePath("Job", "D:\\Claim\\Job", "Job\\OT")).toBe("D:\\Claim\\Job\\OT");
    expect(savePathProblem("Job", "Job\\Claim_form", "Job\\OT")).toBe("");
    expect(savePathProblem("Job", "Job\\Claim_form", "E:\\OT")).toMatch(/OT phải nằm trong/);
  });

  it("scans only reports made after the last claim date", () => {
    const file = (path, day) => ({ name: path.split("/").pop(), webkitRelativePath: path, lastModified: new Date(2026, 11, day, 9).getTime() });
    const files = [file("SA/old.pdf", 10), file("SA/same.pdf", 15), file("SA/A/new.pdf", 16), file("SA/VT1.pdf", 20), file("SA/x.txt", 20)];
    expect(csaFilesToScan(files, new Date(2026, 11, 15)).map(csaRelativePath)).toEqual(["A/new.pdf"]);
  });

  it("does not reread a report whose service date is already known to be old", () => {
    const pdf = { name: "a.pdf", created: new Date(2026, 11, 25, 9), text: "METTLER TOLEDO\nCompany: A\nService Date: 04/11/2026\nState/Province: Dong Nai" };
    const record = serviceDateRecord(pdf, "HCM", "dd/mm/yyyy");
    expect(record.date).toBe("04/11/2026");
    expect(knownOldReport(pdf, record, new Date(2026, 11, 1), "dd/mm/yyyy")).toBe(true);
    expect(knownOldReport(pdf, record, new Date(2026, 10, 1), "dd/mm/yyyy")).toBe(false);
    expect(knownOldReport({ ...pdf, created: new Date(2026, 11, 26) }, record, new Date(2026, 11, 1), "dd/mm/yyyy")).toBe(false);
    expect(knownOldReport(pdf, record, new Date(2026, 11, 1), "mm/dd/yyyy")).toBe(false);
    expect(knownOldReport(pdf, undefined, new Date(2026, 11, 1), "dd/mm/yyyy")).toBe(false);
    expect(serviceDateRecord({ ...pdf, text: "" }, "HCM", "dd/mm/yyyy")).toBe(null);
  });

  it("falls back to the first of this month, or last month before day 5", () => {
    expect(claimDateText(fallbackClaimDate(new Date(2026, 11, 25)))).toBe("01/12/2026");
    expect(claimDateText(fallbackClaimDate(new Date(2026, 11, 5)))).toBe("01/12/2026");
    expect(claimDateText(fallbackClaimDate(new Date(2026, 11, 4)))).toBe("01/11/2026");
    expect(claimDateText(fallbackClaimDate(new Date(2027, 0, 1)))).toBe("01/12/2026");
  });

  it("builds the CSA link next to the claim folder", () => {
    expect(csaLinkPath("D:\\Documents\\Claim\\Job\\Claim_form")).toBe("D:\\Documents\\Claim\\Job\\CSA");
    const bat = csaLinkBat(
      "D:\\Documents\\Claim\\Job\\Claim_form",
      "C:\\Users\\lai-10\\AppData\\Roaming\\Mettler Toledo\\DSM\\GeneratedDocuments\\ServiceAssignments",
    );
    expect(bat).toContain("mklink /J \"D:\\Documents\\Claim\\Job\\CSA\" \"C:\\Users\\lai-10\\AppData\\Roaming\\Mettler Toledo\\DSM\\GeneratedDocuments\\ServiceAssignments\"");
  });

  it("puts yyyyMMMdd at the end of claim file names", () => {
    const date = new Date(2026, 11, 25);
    expect(claimExcelName("HCM", date)).toBe("Claim_Summary_HCM_2026Dec25.xlsx");
    expect(claimPdfName("TINH", date)).toBe("Report_TINH_2026Dec25.pdf");
  });

  it("keeps one hotel row when preview groups already include manuals", () => {
    const hotel = { manual: true, tag: "TINH", date: "08/12/2026", description: "phí khách sạn", amounts: { 6: 850000 } };
    const groups = { TINH: { rows: [hotel], is_tinh: true } };
    const merged = rowsForExport(groups, [hotel]);
    expect(merged.TINH.rows.filter((row) => row.manual)).toHaveLength(1);
    expect(previewRowsForTag(groups, [hotel], "TINH").map((row) => row.description)).toEqual(["phí khách sạn"]);
  });
});

describe("save and history", () => {
  it("TW36 folder or download", () => {
    expect(chooseSaveMode(true)).toBe("folder");
    expect(chooseSaveMode(false)).toBe("download");
  });
  it("TW38 keep 10 claim history", () => {
    let items = [];
    for (let i = 0; i < 11; i += 1) {
      items = rememberClaimExport(items, { rows: [{ date: "01/12/2026" }], manual: [] }, "t" + i);
    }
    expect(items).toHaveLength(10);
    expect(items[0].saved_at).toBe("t10");
  });
  it("TW59 keep 10 OT history", () => {
    let items = [];
    for (let i = 0; i < 11; i += 1) {
      items = rememberOtExport(items, [{ start_date: "01/12/2026", customer: "A", wo: "1" }], "t" + i);
    }
    expect(items).toHaveLength(10);
  });
});

describe("OT rules", () => {
  it("TW40 weekday split", () => {
    const plan = calculate(dt("03/12/2026 06:00"), dt("03/12/2026 20:00"), HOLIDAYS, [], {}, null);
    expect(rowsOf(plan).map(([a, b]) => [a.getHours(), a.getMinutes(), b.getHours(), b.getMinutes()])).toEqual([
      [6, 0, 7, 15],
      [18, 15, 20, 0],
    ]);
  });
  it("TW41 inside window", () => {
    const plan = calculate(dt("03/12/2026 09:00"), dt("03/12/2026 17:00"), HOLIDAYS, [], {}, null);
    expect(plan.files).toHaveLength(0);
    expect(plan.code).toBe("inside_window");
  });
  it("TW42 exact window", () => {
    const plan = calculate(dt("03/12/2026 07:15"), dt("03/12/2026 18:15"), HOLIDAYS, [], {}, null);
    expect(plan.files).toHaveLength(0);
  });
  it("TW43 Saturday", () => {
    const plan = calculate(dt("31/10/2026 08:00"), dt("31/10/2026 17:00"), HOLIDAYS, [], {}, null);
    expect(plan.files).toHaveLength(1);
    expect(plan.files[0].rows).toHaveLength(1);
  });
  it("TW44 holiday", () => {
    const plan = calculate(dt("01/01/2026 08:00"), dt("01/01/2026 17:00"), HOLIDAYS, [], {}, null);
    expect(plan.files).toHaveLength(1);
  });
  it("TW45 reason", () => {
    expect(buildReason("Lắp đặt máy X-ray", "Nhà máy bia Dung Quất", "370383434"))
      .toBe("Lắp đặt máy X-ray cho Nhà máy bia Dung Quất - Work order: 370383434");
  });
  it("TW46 keep overnight", () => {
    const plan = calculate(dt("04/12/2026 18:15"), dt("05/12/2026 10:00"), HOLIDAYS, [], {}, "keep");
    expect(plan.files).toHaveLength(1);
    expect(plan.files[0].rows).toHaveLength(1);
  });
  it("TW47 longer than one night", () => {
    const plan = calculate(dt("01/12/2026 20:00"), dt("03/12/2026 20:00"), HOLIDAYS, [], {}, null);
    expect(plan.files).toHaveLength(3);
  });
  it("TW50 15-minute step", () => {
    expect(clockIssue("07:10", TIME_CHOICES)).toMatch(/15/);
  });
  it("TW51 day count", () => {
    expect(endDateForCount(parseDate("03/12/2026"), 3).getDate()).toBe(5);
  });
  it("TW48 too many rows", () => {
    const rows = [0, 1, 2, 3, 4].map((hour) => ({
      start: new Date(2026, 11, 3, hour, 0),
      end: new Date(2026, 11, 3, hour, 10),
    }));
    expect(exportBlockMessage([{ rows }])).toMatch(/4 dòng/);
  });
  it("TW49 duplicate day blocks every file", () => {
    const first = calculate(dt("03/12/2026 18:15"), dt("03/12/2026 20:00"), HOLIDAYS, [], {}, null);
    const second = calculate(dt("03/12/2026 18:30"), dt("03/12/2026 21:00"), HOLIDAYS, [], {}, null);
    const batch = batchFiles([first, second]);
    expect(batch.files).toHaveLength(0);
    expect(batch.code).toBe("duplicate");
    expect(batch.message).toMatch(/03\/12\/2026/);
  });
});

describe("templates", () => {
  it("TW15 reject workbook without claim sheet", async () => {
    const bytes = new Uint8Array([1, 2, 3, 4]);
    expect(await workbookHasClaimSheet(bytes)).toBe(false);
  });

  it("default claim template keeps sheet and media", async () => {
    const bytes = new Uint8Array(readFileSync("web/templates/Template_Claim.xlsx"));
    expect(await workbookHasClaimSheet(bytes)).toBe(true);
    const filled = await fillClaimWorkbook(bytes, {
      STAFF_NAME_VI: "A", STAFF_NAME_EN: "B", EMP_CODE: "1",
      ACCOUNT: "2", BANK: "3", BRANCH: "4",
    }, [{ date: "01/12/2026", company: "ABC", state: "Dong Nai", is_main: false }], true, 120000);
    expect(await claimSheetHasMedia(filled)).toBe(true);
  });

  it("writes hotel fee into the Hotel fee column", async () => {
    const bytes = new Uint8Array(readFileSync("web/templates/Template_Claim.xlsx"));
    const columns = await claimAmountColumns(bytes);
    expect(columns.find((item) => item.column === 6)?.label).toMatch(/Hotel fee/);
    const filled = await fillClaimWorkbook(bytes, {
      STAFF_NAME_VI: "A", STAFF_NAME_EN: "B", EMP_CODE: "1",
      ACCOUNT: "2", BANK: "3", BRANCH: "4",
    }, [
      { date: "23/12/2026", company: "Amos", state: "Dong Nai", is_main: false, allowance: 120000 },
      { manual: true, date: "08/12/2026", description: "KS Mường Thanh", amounts: { 6: 850000 } },
    ], true, 120000);
    expect(await claimSheetValue(filled, 14, 2)).toBe("KS Mường Thanh");
    expect(await claimSheetValue(filled, 14, 3)).toBe("");
    expect(Number(await claimSheetValue(filled, 14, 6))).toBe(850000);
    expect(await claimSheetValue(filled, 14, 9)).toBe("");
    const withInvoice = await fillClaimWorkbook(bytes, {
      STAFF_NAME_VI: "A", STAFF_NAME_EN: "B", EMP_CODE: "1",
      ACCOUNT: "2", BANK: "3", BRANCH: "4",
    }, [
      { manual: true, date: "08/12/2026", description: "KS Mường Thanh", invoice: "Không có hóa đơn", amounts: { 6: 850000 } },
    ], true, 120000);
    expect(await claimSheetValue(withInvoice, 13, 3)).toBe("");
    expect(Number(await claimSheetValue(withInvoice, 13, 6))).toBe(850000);
  });

  it("caches claim totals and leaves the invoice cell empty", async () => {
    const bytes = new Uint8Array(readFileSync("web/templates/Template_Claim.xlsx"));
    const filled = await fillClaimWorkbook(bytes, {
      STAFF_NAME_VI: "A", STAFF_NAME_EN: "B", EMP_CODE: "1",
      ACCOUNT: "2", BANK: "3", BRANCH: "4",
    }, [
      { date: "23/12/2026", company: "Amos", state: "Dong Nai", is_main: false, allowance: 120000 },
      { manual: true, date: "23/12/2026", description: "KS", invoice: "12345", amounts: { 6: 800000 } },
      { manual: true, date: "23/12/2026", description: "Khóa máy", invoice: "", noInvoice: true, amounts: { 9: 500000 } },
    ], true, 120000);
    expect(await claimSheetFormula(filled, 13, 10)).toBe("SUM(D13:I13)");
    expect(await claimSheetFormula(filled, 13, 14)).toMatch(/^IF\(D13>0/);
    expect(Number(await claimSheetValue(filled, 13, 10))).toBe(120000);
    expect(await claimSheetValue(filled, 13, 14)).toBe("7120200");
    expect(Number(await claimSheetValue(filled, 14, 10))).toBe(800000);
    expect(await claimSheetValue(filled, 14, 14)).toBe("7220100");
    expect(await claimSheetValue(filled, 14, 3)).toBe("12345");
    expect(Number(await claimSheetValue(filled, 15, 10))).toBe(500000);
    expect(String(await claimSheetValue(filled, 15, 14)).trim()).toBe("");
    expect(await claimSheetValue(filled, 15, 3)).toBe("");
    expect(Number(await claimSheetValue(filled, 45, 10))).toBe(1420000);
    expect(await claimSheetFormula(filled, 45, 10)).toBe("SUM(J13:J44)");
    expect(Number(await claimSheetValue(filled, 47, 10))).toBe(1420000);
  });

  it("clears old claim rows when a filled file is reused as the template", async () => {
    const person = { STAFF_NAME_VI: "A", STAFF_NAME_EN: "B", EMP_CODE: "1", ACCOUNT: "9", BANK: "V", BRANCH: "H" };
    const row = (day) => ({ date: day + "/12/2026", company: "Cty " + day, state: "Dong Nai" });
    const hotel = { manual: true, date: "09/12/2026", description: "KS", invoice: "777", amounts: { 6: 850000 } };
    const blank = new Uint8Array(readFileSync("web/templates/Template_Claim.xlsx"));
    const used = await fillClaimWorkbook(blank, person, [row("01"), row("02"), hotel], true, 120000);
    const reused = await fillClaimWorkbook(used, person, [row("07")], true, 120000);
    expect(await claimSheetValue(reused, 13, 1)).toBe("07/12/2026");
    for (const [line, column] of [[14, 1], [14, 2], [14, 4], [15, 1], [15, 3], [15, 6]]) {
      expect(await claimSheetValue(reused, line, column)).toBe("");
    }
    expect(await claimSheetValue(reused, 47, 10)).toBe("120000");
    expect(await claimSheetFormula(reused, 14, 10)).toBe("SUM(D14:I14)");
  });

  it("fits 32 claim rows and refuses more", async () => {
    const person = { STAFF_NAME_VI: "A", STAFF_NAME_EN: "B", EMP_CODE: "1", ACCOUNT: "9", BANK: "V", BRANCH: "H" };
    const rows = Array.from({ length: 33 }, (_, index) => ({ date: "01/12/2026", company: "Cty " + index, state: "Dong Nai" }));
    const blank = new Uint8Array(readFileSync("web/templates/Template_Claim.xlsx"));
    const filled = await fillClaimWorkbook(blank, person, rows.slice(0, 32), true, 100000);
    expect(await claimSheetValue(filled, 44, 2)).toBe("Cty 31 - Dong Nai");
    expect(await claimSheetValue(filled, 47, 10)).toBe("3200000");
    await expect(fillClaimWorkbook(blank, person, rows, true, 100000)).rejects.toThrow("32 dòng");
  });

  it("reads the OT identity from the template", async () => {
    const template = new Uint8Array(readFileSync("web/templates/OT Form.docx"));
    expect(await readOtTemplateFields(template)).toEqual({
      OT_REQUEST_BY: "Lại Hoàng Tuấn", OT_POSITION: "Service PI/T&L Leader", OT_DEPARTMENT: "Service PI/T&L", OT_MANAGER: "Peter Lam",
    });
  });

  it("TW53 fill OT docx", async () => {
    const template = new Uint8Array(readFileSync("web/templates/OT Form.docx"));
    expect(await otTemplateIssue(template)).toBe("");
    const plan = calculate(dt("31/10/2026 08:00"), dt("31/10/2026 17:00"), HOLIDAYS, [], {}, null);
    const filled = await fillOtDocx(template, plan.files[0], {
      request_by: "A", position: "B", department: "C", manager: "D",
    }, "Lắp đặt máy X-ray cho Nhà máy bia Dung Quất - Work order: 370383434", "01:00");
    const text = await docxPlainText(filled);
    expect(text).toContain("Lắp đặt máy X-ray cho Nhà máy bia Dung Quất - Work order: 370383434");
    expect(text).toContain("01:00");
    expect(text).not.toContain("Please replace blue text");
    expect(text).not.toContain("Please refer to the MTVN guideline");
    const zip = await JSZip.loadAsync(filled);
    const table = (await zip.file("word/document.xml").async("string")).split("<w:tbl>")[1].split("</w:tbl>")[0];
    const written = table.split("<w:tc>").filter((cell) => /31\/10\/2026|08:00|17:00|01:00|Dung Quất/.test(cell));
    expect(written.length).toBeGreaterThan(10);
    for (const cell of written) {
      expect(cell).toContain('w:ascii="Arial"');
      expect(cell).toContain('<w:sz w:val="20"/>');
      expect(cell).toContain('<w:top w:val="single"');
    }
    const requestBy = table.split("<w:tr ").find((row) => row.includes("Request by"));
    expect(requestBy.match(/<w:left w:val="\w+"/g)).toEqual(['<w:left w:val="nil"', '<w:left w:val="single"']);
    expect(requestBy.match(/<w:right w:val="\w+"/g)).toEqual(['<w:right w:val="single"', '<w:right w:val="nil"']);
    expect(table.split("<w:tr ").pop().match(/<w:bottom w:val="\w+"/g)).toEqual(['<w:bottom w:val="nil"', '<w:bottom w:val="nil"']);
    const original = await docxPlainText(template);
    expect(original).toContain("Please replace blue text");
  });
});

describe("holiday board", () => {
  it("puts a date into its month column", () => {
    const added = addHoliday("01/01/2026", "16/02/2026");
    expect(added.ok).toBe(true);
    const columns = holidayColumns(added.text);
    expect(columns[0].map((date) => date.getDate())).toEqual([1]);
    expect(columns[1].map((date) => date.getDate())).toEqual([16]);
  });

  it("rejects a bad or duplicate date", () => {
    expect(addHoliday("", "32/01/2026").ok).toBe(false);
    expect(addHoliday("01/01/2026", "01/01/2026").message).toMatch(/đã có/);
  });

  it("removes one date", () => {
    expect(removeHoliday("01/01/2026;16/02/2026", "2026-01-01")).toBe("16/02/2026");
  });
});
