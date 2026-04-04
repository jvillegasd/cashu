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
  // Set auth cookies: visit login first to establish the domain context,
  // then set cookies so the middleware allows access to protected routes.
  cy.visit("/login", { failOnStatusCode: false });
  cy.setCookie("access_token", "test-access-token");
  cy.setCookie("refreshToken", "test-refresh-token");

  // Intercept client-side API calls with fixture data.
  // Use /api/ prefix to avoid matching page navigations.
  cy.intercept("GET", "**/api/accounts*", { fixture: "accounts.json" }).as("getAccounts");
  cy.intercept("GET", "**/api/category-groups*", { fixture: "category-groups.json" }).as("getCategoryGroups");
  cy.intercept("GET", "**/api/categories*", { fixture: "categories.json" }).as("getCategories");
  cy.intercept("GET", "**/api/transactions*", { fixture: "transactions.json" }).as("getTransactions");
  cy.intercept("GET", "**/api/recurrent-transactions*", { fixture: "recurrent.json" }).as("getRecurrent");
  cy.intercept("GET", "**/api/budgets*", { fixture: "budgets.json" }).as("getBudgets");
  cy.intercept("GET", "**/api/auth/me", { fixture: "user.json" }).as("getMe");
  cy.intercept("GET", "**/api/notifications*", { fixture: "notifications-empty.json" }).as("getNotifications");
  cy.intercept("GET", "**/api/notifications/unread-count*", { fixture: "unread-count.json" }).as("getUnreadCount");
  cy.intercept("GET", "**/api/auth/settings*", { fixture: "user.json" }).as("getSettings");
  cy.intercept("PUT", "**/api/auth/tokens", { body: { access_token: "test-token" } }).as("refreshToken");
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
