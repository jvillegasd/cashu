describe("Dashboard Navigation", () => {
  beforeEach(() => {
    // Stub all API calls so pages render without a real backend
    cy.stubApi();
    // Set refresh token cookie so middleware allows access
    cy.setCookie("refreshToken", "test-refresh-token");
  });

  it("loads the dashboard home page", () => {
    cy.visit("/");
    cy.url().should("eq", Cypress.config().baseUrl + "/");
  });

  it("navigates to accounts page", () => {
    cy.visit("/accounts");
    cy.contains("Accounts").should("be.visible");
  });

  it("navigates to transactions page", () => {
    cy.visit("/transactions");
    cy.contains("Transactions").should("be.visible");
  });

  it("navigates to categories page", () => {
    cy.visit("/categories");
    cy.contains("Categories").should("be.visible");
  });

  it("navigates to budgets page", () => {
    cy.visit("/budgets");
    cy.contains("Budget Overview").should("be.visible");
  });

  it("navigates to recurrent page", () => {
    cy.visit("/recurrent");
    cy.contains("Recurrent").should("be.visible");
  });

  it("navigates to settings page", () => {
    cy.visit("/settings");
    cy.contains("Settings").should("be.visible");
  });
});
