import { describe, it, expect } from "vitest";
import { loginPath, loginRecord, newPasswordProblem, RESET_PASSWORD } from "../../web/js/claim-logic.js";

describe("accounts", () => {
  it("keeps a dotted login name usable as a database key", () => {
    expect(loginPath("Nick.Lai")).toBe("autoclaim/logins/nick%2Elai");
  });
  it("reads old, reset and deleted login records", () => {
    expect(loginRecord("u1", "nick")).toEqual({ uid: "u1", email: "nick@autoclaim.local", gone: false });
    expect(loginRecord({ uid: "u2", email: "nick+x@autoclaim.local" }, "nick").email).toBe("nick+x@autoclaim.local");
    expect(loginRecord({ gone: true }, "nick").gone).toBe(true);
    expect(loginRecord(null, "nick")).toBeNull();
  });
  it("refuses to keep the reset password", () => {
    expect(newPasswordProblem(RESET_PASSWORD, RESET_PASSWORD)).toMatch(/khác 12345678/);
    expect(newPasswordProblem("short", "short")).toMatch(/8/);
    expect(newPasswordProblem("matkhaumoi", "matkhaumo")).toMatch(/khác nhau/);
    expect(newPasswordProblem("matkhaumoi", "matkhaumoi")).toBe("");
  });
});
