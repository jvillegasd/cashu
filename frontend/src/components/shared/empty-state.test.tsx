import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { EmptyState } from "./empty-state";

describe("EmptyState", () => {
  it("renders icon, title, and description", () => {
    render(
      <EmptyState
        icon="receipt_long"
        title="No transactions yet"
        description="Record your first transaction."
      />
    );

    expect(screen.getByTestId("empty-state")).toBeInTheDocument();
    expect(screen.getByText("No transactions yet")).toBeInTheDocument();
    expect(
      screen.getByText("Record your first transaction.")
    ).toBeInTheDocument();
    expect(screen.getByText("receipt_long")).toBeInTheDocument();
  });

  it("renders action button with onClick when provided", async () => {
    const user = userEvent.setup();
    let clicked = false;

    render(
      <EmptyState
        icon="add"
        title="Empty"
        description="Nothing here."
        action={{ label: "Add Item", onClick: () => { clicked = true; } }}
      />
    );

    const button = screen.getByRole("button", { name: "Add Item" });
    expect(button).toBeInTheDocument();

    await user.click(button);
    expect(clicked).toBe(true);
  });

  it("renders action as a link when href is provided", () => {
    render(
      <EmptyState
        icon="link"
        title="Empty"
        description="Nothing here."
        action={{ label: "Go There", href: "/accounts" }}
      />
    );

    const link = screen.getByRole("link", { name: "Go There" });
    expect(link).toBeInTheDocument();
    expect(link).toHaveAttribute("href", "/accounts");
  });

  it("does not render action button when no action provided", () => {
    render(
      <EmptyState icon="info" title="Empty" description="Nothing." />
    );

    expect(screen.queryByRole("button")).not.toBeInTheDocument();
    expect(screen.queryByRole("link")).not.toBeInTheDocument();
  });

  it("renders compact variant with smaller layout", () => {
    render(
      <EmptyState
        icon="star"
        title="Compact"
        description="Compact variant."
        compact
      />
    );

    const container = screen.getByTestId("empty-state");
    expect(container).toBeInTheDocument();
    // Compact variant should NOT have the card-style classes
    expect(container.className).toContain("py-8");
    expect(container.className).not.toContain("py-16");
  });

  it("renders full variant with card styling by default", () => {
    render(
      <EmptyState icon="star" title="Full" description="Full variant." />
    );

    const container = screen.getByTestId("empty-state");
    expect(container.className).toContain("rounded-xl");
    expect(container.className).toContain("shadow-ambient");
    expect(container.className).toContain("py-16");
  });
});
