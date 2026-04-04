import { describe, it, expect } from "vitest";
import { formatCurrency, formatCompactCurrency } from "./currency";

describe("formatCurrency", () => {
  it("formats positive amounts", () => {
    expect(formatCurrency(1234.56)).toBe("$1,234.56");
  });

  it("formats zero", () => {
    expect(formatCurrency(0)).toBe("$0.00");
  });

  it("formats negative amounts", () => {
    expect(formatCurrency(-500)).toBe("-$500.00");
  });

  it("rounds to two decimal places", () => {
    expect(formatCurrency(10.999)).toBe("$11.00");
    expect(formatCurrency(10.001)).toBe("$10.00");
  });

  it("respects custom currency", () => {
    const result = formatCurrency(100, "EUR", "en-US");
    expect(result).toContain("100.00");
  });
});

describe("formatCompactCurrency", () => {
  it("uses compact notation for millions", () => {
    const result = formatCompactCurrency(1500000);
    expect(result).toContain("1.5M");
  });

  it("falls back to standard format below 1M", () => {
    expect(formatCompactCurrency(999999)).toBe("$999,999.00");
  });

  it("handles negative millions", () => {
    const result = formatCompactCurrency(-2000000);
    expect(result).toMatch(/2(\.0)?M/);
  });

  it("formats billions in compact notation", () => {
    const result = formatCompactCurrency(2500000000);
    expect(result).toContain("2.5B");
  });

  it("formats tens of millions in compact notation", () => {
    const result = formatCompactCurrency(45000000);
    expect(result).toMatch(/45(\.0)?M/);
  });
});

describe("formatCurrency edge cases", () => {
  it("formats very large numbers with commas", () => {
    expect(formatCurrency(1234567890.12)).toBe("$1,234,567,890.12");
  });

  it("formats small negative expenses", () => {
    expect(formatCurrency(-0.99)).toBe("-$0.99");
  });
});
