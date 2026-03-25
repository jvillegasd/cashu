import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { TrendBadge } from "./trend-badge";

describe("TrendBadge", () => {
  it("shows placeholder when previous is 0", () => {
    render(<TrendBadge current={100} previous={0} />);
    expect(screen.getByText("--%")).toBeInTheDocument();
    expect(screen.getByText("trending_flat")).toBeInTheDocument();
  });

  it("shows positive trend when current exceeds previous", () => {
    render(<TrendBadge current={150} previous={100} />);
    expect(screen.getByText("+50.0%")).toBeInTheDocument();
    expect(screen.getByText("trending_up")).toBeInTheDocument();
  });

  it("shows negative trend when current is below previous", () => {
    render(<TrendBadge current={75} previous={100} />);
    expect(screen.getByText("-25.0%")).toBeInTheDocument();
    expect(screen.getByText("trending_down")).toBeInTheDocument();
  });

  it("shows flat trend when change is within 0.5%", () => {
    render(<TrendBadge current={100.4} previous={100} />);
    expect(screen.getByText("trending_flat")).toBeInTheDocument();
    expect(screen.getByText("+0.4%")).toBeInTheDocument();
  });

  it("applies light variant classes on dark backgrounds", () => {
    const { container } = render(
      <TrendBadge current={150} previous={100} variant="light" />
    );
    const badge = container.firstChild as HTMLElement;
    expect(badge.className).toContain("bg-[#059669]/20");
    expect(badge.className).toContain("text-[#34d399]");
  });

  it("applies dark variant classes on light backgrounds", () => {
    const { container } = render(
      <TrendBadge current={150} previous={100} variant="dark" />
    );
    const badge = container.firstChild as HTMLElement;
    expect(badge.className).toContain("bg-[#059669]/20");
    expect(badge.className).toContain("text-[#34d399]");
  });

  it("applies light variant placeholder classes when previous is 0", () => {
    const { container } = render(
      <TrendBadge current={50} previous={0} variant="light" />
    );
    const badge = container.firstChild as HTMLElement;
    expect(badge.className).toContain("bg-on-primary/10");
    expect(badge.className).toContain("text-on-primary/40");
  });

  it("applies dark variant placeholder classes when previous is 0", () => {
    const { container } = render(
      <TrendBadge current={50} previous={0} variant="dark" />
    );
    const badge = container.firstChild as HTMLElement;
    expect(badge.className).toContain("bg-surface-container-low");
    expect(badge.className).toContain("text-on-surface-variant/40");
  });

  it("applies light variant negative classes", () => {
    const { container } = render(
      <TrendBadge current={50} previous={100} variant="light" />
    );
    const badge = container.firstChild as HTMLElement;
    expect(badge.className).toContain("bg-error/20");
    expect(badge.className).toContain("text-error");
  });

  it("applies dark variant negative classes", () => {
    const { container } = render(
      <TrendBadge current={50} previous={100} variant="dark" />
    );
    const badge = container.firstChild as HTMLElement;
    expect(badge.className).toContain("bg-error/10");
    expect(badge.className).toContain("text-error");
  });

  it("applies light variant flat classes", () => {
    const { container } = render(
      <TrendBadge current={100.1} previous={100} variant="light" />
    );
    const badge = container.firstChild as HTMLElement;
    expect(badge.className).toContain("bg-on-primary/10");
    expect(badge.className).toContain("text-on-primary/40");
  });

  it("applies dark variant flat classes", () => {
    const { container } = render(
      <TrendBadge current={100.1} previous={100} variant="dark" />
    );
    const badge = container.firstChild as HTMLElement;
    expect(badge.className).toContain("bg-surface-container-low");
    expect(badge.className).toContain("text-on-surface-variant/40");
  });

  it("shows placeholder when both values are 0", () => {
    render(<TrendBadge current={0} previous={0} />);
    expect(screen.getByText("--%")).toBeInTheDocument();
    expect(screen.getByText("trending_flat")).toBeInTheDocument();
  });

  it("handles negative previous value correctly", () => {
    // previous = -100, current = 50 → ((50 - (-100)) / |-100|) * 100 = 150%
    render(<TrendBadge current={50} previous={-100} />);
    expect(screen.getByText("+150.0%")).toBeInTheDocument();
    expect(screen.getByText("trending_up")).toBeInTheDocument();
  });

  it("handles both negative values correctly", () => {
    // previous = -100, current = -50 → ((-50 - (-100)) / |-100|) * 100 = 50%
    render(<TrendBadge current={-50} previous={-100} />);
    expect(screen.getByText("+50.0%")).toBeInTheDocument();
    expect(screen.getByText("trending_up")).toBeInTheDocument();
  });

  it("handles worsening negative values correctly", () => {
    // previous = -100, current = -200 → ((-200 - (-100)) / |-100|) * 100 = -100%
    render(<TrendBadge current={-200} previous={-100} />);
    expect(screen.getByText("-100.0%")).toBeInTheDocument();
    expect(screen.getByText("trending_down")).toBeInTheDocument();
  });

  it("defaults to dark variant", () => {
    const { container } = render(
      <TrendBadge current={50} previous={0} />
    );
    const badge = container.firstChild as HTMLElement;
    expect(badge.className).toContain("bg-surface-container-low");
  });
});
