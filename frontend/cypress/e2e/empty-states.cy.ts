// E2E tests for empty states — uses real login with test@test.com which has zero data

// Suppress Next.js hydration errors in Cypress
Cypress.on("uncaught:exception", (err) => {
  if (
    err.message.includes("Hydration") ||
    err.message.includes("hydrat") ||
    err.message.includes("NEXT_REDIRECT")
  ) {
    return false;
  }
});

describe("Empty States", () => {
  beforeEach(() => {
    // Real login via the UI
    cy.visit("/login");
    cy.get("input[placeholder='you@example.com']").type("test@test.com");
    cy.get("input[placeholder='Enter your password']").type("Password123!");
    cy.contains("Sign In").click();
    cy.url().should("not.include", "/login");
  });

  describe("Dashboard", () => {
    it("shows period summary empty state", () => {
      cy.visit("/");
      cy.contains("No activity yet", { timeout: 10000 }).should("be.visible");
    });

    it("shows accounts overview empty state", () => {
      cy.visit("/");
      cy.contains("No accounts yet", { timeout: 10000 }).should("be.visible");
      cy.contains("$0.00").should("be.visible");
    });

    it("shows spending breakdown empty state", () => {
      cy.visit("/");
      cy.contains("No spending data yet", { timeout: 10000 }).should("be.visible");
    });

    it("shows upcoming payments empty state", () => {
      cy.visit("/");
      cy.contains("No upcoming payments", { timeout: 10000 }).should("be.visible");
      cy.contains("Manage Recurrent").should("have.attr", "href", "/recurrent");
    });
  });

  describe("Transactions Page", () => {
    it("shows empty state with Add Transaction CTA", () => {
      cy.visit("/transactions");
      cy.contains("No transactions yet", { timeout: 10000 }).should("be.visible");
      cy.get("[data-testid='empty-state']").contains("Add Transaction").should("be.visible");
    });

    it("opens add transaction sheet from empty state CTA", () => {
      cy.visit("/transactions");
      cy.contains("No transactions yet", { timeout: 10000 });
      cy.get("[data-testid='empty-state']").contains("Add Transaction").click({ force: true });
      cy.contains("New Transaction").should("be.visible");
    });
  });

  describe("Accounts Page", () => {
    it("shows empty state with Add Account CTA", () => {
      cy.visit("/accounts");
      cy.contains("Set up your accounts", { timeout: 10000 }).should("be.visible");
      cy.get("[data-testid='empty-state']").contains("Add Account").should("be.visible");
    });

    it("opens add account sheet from empty state CTA", () => {
      cy.visit("/accounts");
      cy.contains("Set up your accounts", { timeout: 10000 });
      cy.get("[data-testid='empty-state']").contains("Add Account").click({ force: true });
      cy.get("input[placeholder='e.g. Main Checking']").should("be.visible");
    });
  });

  describe("Recurrent Page", () => {
    it("shows empty state with New Item CTA", () => {
      cy.visit("/recurrent");
      cy.contains("No recurring items yet", { timeout: 10000 }).should("be.visible");
      cy.contains("Track your subscriptions").should("be.visible");
    });
  });

  describe("Categories Page", () => {
    it("shows empty state with Add Category CTA", () => {
      cy.visit("/categories");
      cy.contains("Define your categories", { timeout: 10000 }).should("be.visible");
      cy.get("[data-testid='empty-state']").contains("Add Category").should("be.visible");
    });
  });
});
