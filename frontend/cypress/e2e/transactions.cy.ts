describe("Transactions Page", () => {
  beforeEach(() => {
    cy.stubApi();
    cy.setCookie("refreshToken", "test-refresh-token");
  });

  it("displays transaction table with data", () => {
    cy.visit("/transactions");
    cy.wait("@getTransactions");

    cy.contains("Landlord").should("be.visible");
    cy.contains("ACME Corp").should("be.visible");
  });

  it("shows pagination controls", () => {
    cy.visit("/transactions");
    cy.wait("@getTransactions");

    cy.contains("Showing").should("be.visible");
    cy.contains("Page").should("be.visible");
  });

  it("toggles between table and calendar view", () => {
    cy.visit("/transactions");
    cy.wait("@getTransactions");

    // Default is table view
    cy.get("table").should("exist");

    // Switch to calendar
    cy.contains("button", "Calendar").click();
    cy.contains("Financial Calendar").should("be.visible");

    // Switch back to table
    cy.contains("button", "Table").click();
    cy.get("table").should("exist");
  });

  it("opens add transaction sheet", () => {
    cy.visit("/transactions");
    cy.wait("@getTransactions");

    cy.contains("Add Transaction").click();
    cy.contains("New Transaction").should("be.visible");
  });

  it("shows income with positive formatting", () => {
    cy.visit("/transactions");
    cy.wait("@getTransactions");

    // ACME Corp is income
    cy.contains("ACME Corp")
      .closest("tr")
      .within(() => {
        cy.contains("+ $5,000.00").should("be.visible");
      });
  });

  it("shows sidebar with income and expense summary", () => {
    cy.visit("/transactions");
    cy.wait("@getTransactions");

    cy.contains("Monthly Income").should("be.visible");
    cy.contains("Expenses").should("be.visible");
  });
});
