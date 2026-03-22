import { PageHeader } from "@/components/layout/page-header";

describe("PageHeader", () => {
  it("renders title", () => {
    cy.mount(<PageHeader title="Accounts" />);
    cy.get("h1").should("contain.text", "Accounts");
  });

  it("renders subtitle when provided", () => {
    cy.mount(<PageHeader title="Accounts" subtitle="Manage your portfolio" />);
    cy.contains("Manage your portfolio").should("be.visible");
  });

  it("does not render subtitle when omitted", () => {
    cy.mount(<PageHeader title="Accounts" />);
    cy.get("p").should("not.exist");
  });

  it("renders actions slot", () => {
    cy.mount(
      <PageHeader
        title="Test"
        actions={<button data-testid="action-btn">Add</button>}
      />,
    );
    cy.get("[data-testid='action-btn']").should("be.visible").and("contain.text", "Add");
  });

  it("accepts ReactNode as title", () => {
    cy.mount(
      <PageHeader
        title={<span data-testid="custom-title">Custom <strong>Title</strong></span>}
      />,
    );
    cy.get("[data-testid='custom-title']").should("exist");
    cy.get("strong").should("contain.text", "Title");
  });
});
