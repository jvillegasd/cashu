import { EmptyState } from "@/components/shared/empty-state";

describe("EmptyState", () => {
  it("renders full variant with icon, title, description", () => {
    cy.mount(
      <EmptyState
        icon="receipt_long"
        title="No transactions yet"
        description="Record your first transaction to start tracking."
      />
    );

    cy.get("[data-testid='empty-state']").should("be.visible");
    cy.contains("No transactions yet").should("be.visible");
    cy.contains("Record your first transaction to start tracking.").should("be.visible");
    cy.get(".material-symbols-outlined").should("contain.text", "receipt_long");
  });

  it("renders action button and fires onClick", () => {
    const onClick = cy.stub().as("clickHandler");

    cy.mount(
      <EmptyState
        icon="add"
        title="Empty"
        description="Nothing here."
        action={{ label: "Add Item", onClick }}
      />
    );

    cy.contains("Add Item").should("be.visible").click();
    cy.get("@clickHandler").should("have.been.calledOnce");
  });

  it("renders action as link when href provided", () => {
    cy.mount(
      <EmptyState
        icon="link"
        title="Empty"
        description="Nothing."
        action={{ label: "Go Somewhere", href: "/accounts" }}
      />
    );

    cy.contains("Go Somewhere")
      .should("be.visible")
      .should("have.attr", "href", "/accounts");
  });

  it("does not render action when not provided", () => {
    cy.mount(
      <EmptyState icon="info" title="Empty" description="Nothing." />
    );

    cy.get("button").should("not.exist");
    cy.get("a").should("not.exist");
  });

  it("renders compact variant", () => {
    cy.mount(
      <EmptyState
        icon="star"
        title="Compact"
        description="Smaller layout."
        compact
      />
    );

    cy.get("[data-testid='empty-state']").should("be.visible");
    cy.contains("Compact").should("be.visible");
    // Compact should NOT have the card shadow
    cy.get("[data-testid='empty-state']").should("not.have.class", "shadow-ambient");
  });

  it("renders full variant with card styling by default", () => {
    cy.mount(
      <EmptyState icon="star" title="Full" description="Full layout." />
    );

    cy.get("[data-testid='empty-state']")
      .should("have.class", "rounded-xl")
      .and("have.class", "shadow-ambient");
  });
});
