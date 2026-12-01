import { describe, expect, it } from "vitest";

import { direction, formatCount, formatLkr, formatPct, formatPrice, formatSlt } from "./format";

describe("format", () => {
  it("formats decimal strings from the API", () => {
    expect(formatPrice("201.5000")).toBe("201.50");
    expect(formatPrice("1234567.891")).toBe("1,234,567.89");
    expect(formatPrice(null)).toBe("–");
    expect(formatPrice("not a number")).toBe("–");
  });

  it("signs percentages with a real minus", () => {
    expect(formatPct("1.874")).toBe("+1.87%");
    expect(formatPct("-0.92")).toBe("−0.92%");
    expect(formatPct(0)).toBe("0.00%");
  });

  it("uses Mn and Bn for LKR", () => {
    expect(formatLkr("3456789012.25")).toBe("LKR 3.46 Bn");
    expect(formatLkr("98765432")).toBe("LKR 98.8 Mn");
    expect(formatLkr("950")).toBe("LKR 950.00");
  });

  it("formats counts and direction", () => {
    expect(formatCount(15234)).toBe("15,234");
    expect(direction("-0.1")).toBe("down");
    expect(direction("0")).toBe("flat");
    expect(direction(undefined)).toBe("flat");
  });

  it("shows times in Sri Lanka time", () => {
    expect(formatSlt("2026-12-01T09:00:00Z")).toBe("1 Dec, 14:30 SLT");
    expect(formatSlt(null)).toBe("–");
  });
});
