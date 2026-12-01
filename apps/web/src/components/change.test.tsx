import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Change } from "./change";
import { SignalPill, signalLabel } from "./signal-pill";

describe("Change", () => {
  it("colours and signs moves", () => {
    render(<Change value="1.5" />);
    const el = screen.getByText("+1.50%");
    expect(el).toHaveAttribute("data-direction", "up");
    expect(el.className).toContain("text-up");
  });

  it("shows a dash for missing values", () => {
    render(<Change value={null} />);
    expect(screen.getByText("–")).toHaveAttribute("data-direction", "flat");
  });
});

describe("SignalPill", () => {
  it("uses action words by default and score words when configured", () => {
    expect(signalLabel("BUY", "action")).toBe("Buy");
    expect(signalLabel("SELL", "score")).toBe("Negative");
    render(<SignalPill verdict="HOLD" style="action" />);
    expect(screen.getByText("Hold")).toBeInTheDocument();
  });
});
