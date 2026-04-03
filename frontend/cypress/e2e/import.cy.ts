describe("Import Flow", () => {
  beforeEach(() => {
    cy.stubApi();
    cy.setCookie("refreshToken", "test-refresh-token");
  });

  it("opens import dialog from transactions page", () => {
    cy.visit("/transactions");
    cy.wait("@getTransactions");

    cy.contains("Import").click();
    cy.contains("Import Transactions").should("be.visible");
    cy.contains("Upload a CSV file").should("be.visible");
  });

  it("shows account dropdown with accounts from API", () => {
    cy.visit("/transactions");
    cy.wait("@getTransactions");

    cy.contains("Import").click();
    cy.wait("@getAccounts");

    cy.contains("Select an account").should("be.visible");
    cy.get("select").filter(":visible").first().find("option").then((options) => {
      const texts = [...options].map((o) => o.text);
      expect(texts).to.include("Main Checking");
      expect(texts).to.include("Savings Account");
    });
  });

  it("can select a CSV file and see file info", () => {
    cy.visit("/transactions");
    cy.wait("@getTransactions");

    cy.contains("Import").click();

    cy.get("input[type='file']").selectFile(
      { contents: Cypress.Buffer.from("date,payee,amount\n2024-03-15,Store,-50\n"), fileName: "my-transactions.csv" },
      { force: true },
    );
    cy.contains("my-transactions.csv").should("be.visible");
  });

  it("completes full import flow successfully", () => {
    cy.intercept("POST", "**/transactions/import", {
      statusCode: 200,
      body: { imported: 3, skipped: 0, errors: [] },
    }).as("importApi");

    cy.visit("/transactions");
    cy.wait("@getTransactions");

    // Open dialog
    cy.contains("Import").click();
    cy.wait("@getAccounts");

    // Select file
    cy.get("input[type='file']").selectFile(
      {
        contents: Cypress.Buffer.from(
          "date,payee,amount\n2024-03-01,Grocery,-85.50\n2024-03-02,Coffee,-4.25\n2024-03-03,Gas,-45.00\n",
        ),
        fileName: "march-transactions.csv",
      },
      { force: true },
    );
    cy.contains("march-transactions.csv").should("be.visible");

    // Select account
    cy.get("select").filter(":visible").first().select("1", { force: true });

    // Submit
    cy.contains("button", "Import").click({ force: true });
    cy.wait("@importApi");

    // Verify success toast
    cy.contains("Import Complete").should("be.visible");
    cy.contains("3 transactions imported").should("be.visible");

    // Dialog should close
    cy.contains("Import Transactions").should("not.exist");
  });

  it("shows error when import fails", () => {
    cy.intercept("POST", "**/transactions/import", {
      statusCode: 400,
      body: { detail: "Missing required columns: payee" },
    }).as("importApi");

    cy.visit("/transactions");
    cy.wait("@getTransactions");

    cy.contains("Import").click();
    cy.wait("@getAccounts");

    cy.get("input[type='file']").selectFile(
      { contents: Cypress.Buffer.from("date,amount\n2024-03-15,-50\n"), fileName: "bad.csv" },
      { force: true },
    );
    cy.get("select").filter(":visible").first().select("1", { force: true });
    cy.contains("button", "Import").click({ force: true });
    cy.wait("@importApi");

    cy.contains("Import Failed").should("be.visible");
    cy.contains("Missing required columns").should("be.visible");
  });

  it("can expand and configure advanced settings", () => {
    cy.visit("/transactions");
    cy.wait("@getTransactions");

    cy.contains("Import").click();

    // Advanced settings hidden by default
    cy.contains("Delimiter").should("not.exist");

    // Expand
    cy.contains("Advanced Settings").click({ force: true });
    cy.contains("Delimiter").should("be.visible");
    cy.contains("Currency Override").should("be.visible");
    cy.contains("Encoding").should("be.visible");

    // Change delimiter to semicolon
    cy.get("select").filter(":visible").eq(1).select(";", { force: true });

    // Type currency override
    cy.get("input[placeholder*='USD']").type("EUR", { force: true });
    cy.get("input[placeholder*='USD']").should("have.value", "EUR");
  });

  it("closes dialog and resets state on cancel", () => {
    cy.visit("/transactions");
    cy.wait("@getTransactions");

    cy.contains("Import").click();

    // Select a file
    cy.get("input[type='file']").selectFile(
      { contents: Cypress.Buffer.from("date,payee,amount\n"), fileName: "test.csv" },
      { force: true },
    );
    cy.contains("test.csv").should("be.visible");

    // Cancel
    cy.contains("Cancel").click({ force: true });
    cy.contains("Import Transactions").should("not.exist");

    // Reopen — state should be reset
    cy.contains("Import").click();
    cy.contains("Drop your file here").should("be.visible");
    cy.contains("button", "Import").should("be.disabled");
  });
});
