/// <reference types="cypress" />

// Login helper for e2e tests — sets a mock refresh token cookie
// so the middleware allows access to protected routes.
Cypress.Commands.add("login", (email?: string, password?: string) => {
  const e = email ?? "test@example.com";
  const p = password ?? "TestPass123!";

  cy.session(
    [e, p],
    () => {
      cy.request({
        method: "POST",
        url: `${Cypress.env("API_URL") || "http://localhost:8000"}/auth/tokens`,
        body: { email: e, password: p },
        failOnStatusCode: false,
      }).then((resp) => {
        if (resp.status === 200) {
          // Token stored in HttpOnly cookie by the backend
          window.localStorage.setItem("__cy_authenticated", "true");
        }
      });
    },
    {
      validate() {
        // Cookie check — middleware looks for refreshToken
        cy.getCookie("refreshToken").should("exist");
      },
    },
  );
});

// Stub API responses for e2e tests that don't need a real backend
Cypress.Commands.add("stubApi", () => {
  cy.intercept("GET", "**/accounts*", { fixture: "accounts.json" }).as("getAccounts");
  cy.intercept("GET", "**/category-groups*", { fixture: "category-groups.json" }).as("getCategoryGroups");
  cy.intercept("GET", "**/categories*", { fixture: "categories.json" }).as("getCategories");
  cy.intercept("GET", "**/transactions*", { fixture: "transactions.json" }).as("getTransactions");
  cy.intercept("GET", "**/recurrent-transactions*", { fixture: "recurrent.json" }).as("getRecurrent");
  cy.intercept("GET", "**/budgets*", { fixture: "budgets.json" }).as("getBudgets");
  cy.intercept("GET", "**/auth/me", { fixture: "user.json" }).as("getMe");
  cy.intercept("PUT", "**/auth/tokens", { body: { access_token: "test-token" } }).as("refreshToken");
});

declare global {
  // eslint-disable-next-line @typescript-eslint/no-namespace
  namespace Cypress {
    interface Chainable {
      login(email?: string, password?: string): Chainable<void>;
      stubApi(): Chainable<void>;
    }
  }
}
