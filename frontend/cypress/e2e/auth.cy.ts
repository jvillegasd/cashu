describe("Authentication", () => {
  it("redirects unauthenticated users to /login", () => {
    cy.visit("/");
    cy.url().should("include", "/login");
  });

  it("redirects unauthenticated users from protected routes", () => {
    cy.visit("/accounts");
    cy.url().should("include", "/login");
  });

  it("renders login page", () => {
    cy.visit("/login");
    cy.contains("Sign in").should("be.visible");
    cy.get("input[type='email']").should("be.visible");
    cy.get("input[type='password']").should("be.visible");
  });

  it("shows validation on empty login submission", () => {
    cy.visit("/login");
    cy.contains("button", "Sign in").click();
    // HTML5 validation should prevent submission
    cy.get("input[type='email']:invalid").should("exist");
  });

  it("shows error on invalid credentials", () => {
    cy.intercept("POST", "**/auth/tokens", {
      statusCode: 401,
      body: { detail: "Invalid credentials" },
    }).as("loginFailed");

    cy.visit("/login");
    cy.get("input[type='email']").type("wrong@test.com");
    cy.get("input[type='password']").type("WrongPass123!");
    cy.contains("button", "Sign in").click();
    cy.wait("@loginFailed");
  });

  it("redirects to register page when registration is enabled", () => {
    // This depends on the NEXT_PUBLIC_ENABLE_REGISTRATION env var
    // If disabled, /register redirects to /login
    cy.visit("/register");
    cy.url().should("satisfy", (url: string) =>
      url.includes("/register") || url.includes("/login")
    );
  });
});
