describe("Categories Page", () => {
  beforeEach(() => {
    cy.stubApi();
    cy.setCookie("refreshToken", "test-refresh-token");
  });

  it("displays category groups with nested categories", () => {
    cy.visit("/categories");
    cy.wait(["@getCategoryGroups", "@getCategories"]);

    cy.contains("Housing").should("be.visible");
    cy.contains("Rent").should("be.visible");
    cy.contains("Income").should("be.visible");
  });

  it("displays standalone categories under Ungrouped", () => {
    cy.visit("/categories");
    cy.wait(["@getCategoryGroups", "@getCategories"]);

    cy.contains("Ungrouped").should("be.visible");
    cy.contains("Miscellaneous").should("be.visible");
  });

  it("shows income indicator for income groups", () => {
    cy.visit("/categories");
    cy.wait(["@getCategoryGroups", "@getCategories"]);

    // Income group should have check_circle icon
    cy.contains("Income")
      .closest("[class*='grid']")
      .find(".material-symbols-outlined")
      .should("contain.text", "check_circle");
  });

  it("shows pagination", () => {
    cy.visit("/categories");
    cy.wait(["@getCategoryGroups", "@getCategories"]);

    cy.contains("Showing").should("be.visible");
    cy.contains("Page").should("be.visible");
  });

  it("opens add category dropdown", () => {
    cy.visit("/categories");
    cy.wait(["@getCategoryGroups", "@getCategories"]);

    cy.contains("Add Category").first().click();
    cy.contains("Add Category Group").should("be.visible");
  });

  it("collapses and expands category groups", () => {
    cy.visit("/categories");
    cy.wait(["@getCategoryGroups", "@getCategories"]);

    // Rent should be visible under Housing
    cy.contains("Rent").should("be.visible");

    // Click expand toggle on Housing group
    cy.contains("Housing")
      .closest("[class*='grid']")
      .find("button")
      .first()
      .click();

    // Rent should be hidden
    cy.contains("Rent").should("not.exist");
  });
});
