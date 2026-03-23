describe("Accounts Page", () => {
  beforeEach(() => {
    cy.stubApi();
    cy.setCookie("refreshToken", "test-refresh-token");
  });

  it("displays account groups with balances", () => {
    cy.visit("/accounts");
    cy.wait("@getAccounts");

    cy.contains("Cash & Banking").should("be.visible");
    cy.contains("Main Checking").should("be.visible");
    cy.contains("$5,200.50").should("be.visible");
  });

  it("displays credit card accounts", () => {
    cy.visit("/accounts");
    cy.wait("@getAccounts");

    cy.contains("Credit Cards").should("be.visible");
    cy.contains("Visa ****4242").should("be.visible");
  });

  it("shows net worth in sidebar", () => {
    cy.visit("/accounts");
    cy.wait("@getAccounts");

    cy.contains("Est. Net Worth").should("be.visible");
  });

  it("opens add account sheet", () => {
    cy.visit("/accounts");
    cy.wait("@getAccounts");

    cy.contains("Add Account").click();
    cy.contains("Add Account").should("be.visible");
    cy.get("input[placeholder='e.g. Main Checking']").should("be.visible");
  });

  it("opens account sheet on row click", () => {
    cy.visit("/accounts");
    cy.wait("@getAccounts");

    cy.contains("Main Checking").click();
    cy.contains("Update Account").should("be.visible");
  });

  it("collapses and expands account groups", () => {
    cy.visit("/accounts");
    cy.wait("@getAccounts");

    // Accounts should be visible initially
    cy.contains("Main Checking").should("be.visible");

    // Click group header to collapse
    cy.contains("Cash & Banking").click();
    // Individual accounts should be hidden
    cy.contains("Main Checking").should("not.exist");

    // Click again to expand
    cy.contains("Cash & Banking").click();
    cy.contains("Main Checking").should("be.visible");
  });
});
