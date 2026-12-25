import { describe, it, expect } from "vitest";
import { clockIssue, tidyClock, TIME_CHOICES } from "../../web/js/ot-logic.js";

describe("typed OT time", () => {
  it.each([["10", "10:00"], ["7", "07:00"], ["7:30", "07:30"], ["730", "07:30"], ["1745", "17:45"], ["7h30", "07:30"], ["7h", "07:00"], ["0", "00:00"]])("%s becomes %s", (typed, wanted) => {
    expect(tidyClock(typed)).toBe(wanted);
    expect(clockIssue(tidyClock(typed), TIME_CHOICES)).toBe("");
  });
  it.each(["25", "abc", "7:3", "10:75", "", "07:10"])("%s stays wrong", (typed) => {
    expect(clockIssue(tidyClock(typed), TIME_CHOICES)).not.toBe("");
  });
});
