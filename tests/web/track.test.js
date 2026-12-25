import { describe, expect, it } from "vitest";
import {
  jobDueAmount, otFileHours, makeJobItem, makeOtItem, applyJobReceipt, applyOtReceipt,
  jobReceived, jobWaiting, needsMore, isOverdue, waitingTotals, expectedDateIssue, closeNote,
} from "../../web/js/track-logic.js";

function span(start, end) {
  return { start: new Date(start), end: new Date(end) };
}

describe("claim tracking", () => {
  it("TT01 job due amount", () => {
    const rows = [
      { company: "A", allowance: 200000 },
      { company: "B", allowance: 200000 },
      { company: "N/A" },
      { manual: true, amounts: { 9: 50000 } },
    ];
    expect(jobDueAmount(rows, 200000)).toBe(450000);
  });

  it("TT02 only N/A rows", () => {
    expect(jobDueAmount([{ company: "N/A" }], 200000)).toBe(0);
  });

  it("TT03 ot hours minus break", () => {
    const file = { rows: [span("2026-12-25T18:15:00", "2026-12-25T20:00:00")] };
    expect(otFileHours(file, "01:00")).toBe(0.75);
  });

  it("TT04 break longer than rows", () => {
    const file = { rows: [span("2026-12-25T18:15:00", "2026-12-25T18:45:00")] };
    expect(otFileHours(file, "01:00")).toBe(0);
  });

  it("TT05 partial job receipt stays waiting", () => {
    const item = makeJobItem({ label: "Job", due_amount: 450000 }, "30/12/2026", "t1");
    const result = applyJobReceipt(item, {
      at: "26/12/2026", amount: 200000, reason: "Chuyển thiếu", expected_date: "30/12/2026", wait_more: true,
    });
    expect(result.ok).toBe(true);
    expect(jobReceived(result.item)).toBe(200000);
    expect(jobWaiting(result.item)).toBe(250000);
    expect(needsMore(result.item)).toBe(true);
  });

  it("TT06 full job receipt", () => {
    const item = makeJobItem({ label: "Job", due_amount: 450000 }, "30/12/2026", "t1");
    const result = applyJobReceipt(item, { at: "26/12/2026", amount: 450000 });
    expect(result.item.status).toBe("paid");
    expect(needsMore(result.item)).toBe(false);
    expect(jobWaiting(result.item)).toBe(0);
  });

  it("TT07 over receipt counts as paid", () => {
    const item = makeJobItem({ label: "Job", due_amount: 450000 }, "30/12/2026", "t1");
    const result = applyJobReceipt(item, { at: "26/12/2026", amount: 500000 });
    expect(result.item.status).toBe("paid");
    expect(needsMore(result.item)).toBe(false);
  });

  it("TT08 close without waiting more", () => {
    const item = makeJobItem({ label: "Job", due_amount: 450000 }, "30/12/2026", "t1");
    const result = applyJobReceipt(item, {
      at: "26/12/2026", amount: 200000, reason: "Thiếu chứng từ", expected_date: "30/12/2026", wait_more: false,
    });
    expect(result.item.status).toBe("closed");
    expect(jobReceived(result.item)).toBe(200000);
    expect(jobWaiting(result.item)).toBe(0);
    expect(closeNote(result.item)).toBe("");
    expect(closeNote(result.item)).not.toMatch(/còn thiếu/i);
  });

  it("TT08b closing a short receipt needs no expected date", () => {
    const item = makeJobItem({ label: "Job", due_amount: 450000 }, "30/12/2026", "t1");
    const short = { at: "26/12/2026", amount: 200000, reason: "Thiếu chứng từ", expected_date: "" };
    const closed = applyJobReceipt(item, { ...short, wait_more: false });
    expect(closed.item.status).toBe("closed");
    expect(closed.item.expected_date).toBe("30/12/2026");
    expect(applyJobReceipt(item, { ...short, wait_more: true }).ok).toBe(false);
  });

  it("TT09 partial ot receipt keeps date and description", () => {
    const item = makeOtItem([
      { request_date: "25/12/2026", description: "Job A", hours: 1 },
      { request_date: "26/12/2026", description: "Job B", hours: 2 },
    ], "30/12/2026", "t2", "OT");
    const result = applyOtReceipt(item, {
      at: "27/12/2026", line_indexes: [0], reason: "Công ty chưa duyệt", expected_date: "30/12/2026", wait_more: true,
    });
    expect(result.item.lines[0].received).toBe(true);
    expect(result.item.lines[1].received).toBe(false);
    expect(result.item.lines[1].request_date).toBe("26/12/2026");
    expect(result.item.lines[1].description).toBe("Job B");
    expect(needsMore(result.item)).toBe(true);
  });

  it("TT10 missing reason does not save", () => {
    const item = makeJobItem({ label: "Job", due_amount: 450000 }, "30/12/2026", "t1");
    const result = applyJobReceipt(item, {
      at: "26/12/2026", amount: 200000, expected_date: "30/12/2026", wait_more: true,
    });
    expect(result.ok).toBe(false);
    expect(result.item.receipts).toEqual([]);
  });

  it("TT11 incomplete receipt stores reason and new date", () => {
    const item = makeJobItem({ label: "Job", due_amount: 450000 }, "28/12/2026", "t1");
    const result = applyJobReceipt(item, {
      at: "26/12/2026", amount: 100000, reason: "Chuyển thiếu", expected_date: "02/01/2027", wait_more: true,
    });
    expect(result.item.reason).toBe("Chuyển thiếu");
    expect(result.item.expected_date).toBe("02/01/2027");
  });

  it("TT12 due date today is not overdue", () => {
    const item = makeJobItem({ label: "Job", due_amount: 450000 }, "25/12/2026", "t1");
    expect(isOverdue(item, new Date(2026, 11, 25))).toBe(false);
  });

  it("TT13 day after due date is overdue", () => {
    const item = makeJobItem({ label: "Job", due_amount: 450000 }, "25/12/2026", "t1");
    expect(isOverdue(item, new Date(2026, 11, 26))).toBe(true);
  });

  it("TT14 paid or closed is not overdue", () => {
    const paid = makeJobItem({ label: "Job", due_amount: 100 }, "25/12/2026", "t1");
    paid.status = "paid";
    const closed = makeJobItem({ label: "Job", due_amount: 100 }, "25/12/2026", "t2");
    closed.status = "closed";
    expect(isOverdue(paid, new Date(2026, 11, 26))).toBe(false);
    expect(isOverdue(closed, new Date(2026, 11, 26))).toBe(false);
  });

  it("TT15 waiting totals stay separate", () => {
    const job = makeJobItem({ label: "Job", due_amount: 250000 }, "30/12/2026", "t1");
    const ot = makeOtItem([{ request_date: "25/12/2026", description: "OT", hours: 1.5 }], "30/12/2026", "t2", "OT");
    expect(waitingTotals([job, ot])).toEqual({ job: 250000, ot: 1.5 });
  });

  it("TT16 bad expected date", () => {
    expect(expectedDateIssue("32/12/2026")).toMatch(/dd\/mm\/yyyy/);
  });
});
