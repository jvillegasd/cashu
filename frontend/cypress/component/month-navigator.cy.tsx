import { MonthNavigator } from "@/components/shared/month-navigator";

describe("MonthNavigator", () => {
  let defaultProps: {
    month: Date;
    onPrev: ReturnType<typeof cy.stub>;
    onNext: ReturnType<typeof cy.stub>;
    onSelect: ReturnType<typeof cy.stub>;
  };

  beforeEach(() => {
    defaultProps = {
      month: new Date(2024, 2, 1), // March 2024
      onPrev: cy.stub().as("onPrev"),
      onNext: cy.stub().as("onNext"),
      onSelect: cy.stub().as("onSelect"),
    };
  });

  it("displays the current month and year", () => {
    cy.mount(<MonthNavigator {...defaultProps} />);
    cy.contains("March 2024").should("be.visible");
  });

  it("calls onPrev when left arrow clicked", () => {
    cy.mount(<MonthNavigator {...defaultProps} />);
    cy.get("button").first().click();
    cy.get("@onPrev").should("have.been.calledOnce");
  });

  it("calls onNext when right arrow clicked", () => {
    cy.mount(<MonthNavigator {...defaultProps} />);
    cy.get("button").last().click();
    cy.get("@onNext").should("have.been.calledOnce");
  });

  it("opens month picker on label click", () => {
    cy.mount(<MonthNavigator {...defaultProps} />);
    cy.contains("March 2024").click();
    // Month grid should appear with 12 months
    cy.contains("Jan").should("be.visible");
    cy.contains("Dec").should("be.visible");
  });

  it("shows the year in picker header", () => {
    cy.mount(<MonthNavigator {...defaultProps} />);
    cy.contains("March 2024").click();
    cy.contains("2024").should("be.visible");
  });

  it("calls onSelect when a month is picked", () => {
    cy.mount(<MonthNavigator {...defaultProps} />);
    cy.contains("March 2024").click();
    cy.contains("Jun").click();
    cy.get("@onSelect").should("have.been.calledOnce");
    // The argument should be a Date for June 2024
    cy.get("@onSelect").then((stub) => {
      const arg = (stub as unknown as Cypress.Agent<sinon.SinonStub>).firstCall.args[0];
      expect(arg.getMonth()).to.equal(5); // June = 5
      expect(arg.getFullYear()).to.equal(2024);
    });
  });

  it("navigates years in picker", () => {
    cy.mount(<MonthNavigator {...defaultProps} />);
    cy.contains("March 2024").click();

    // Navigate to previous year
    cy.get("[class*='absolute']").find("button").first().click();
    cy.contains("2023").should("be.visible");

    // Navigate to next year
    cy.get("[class*='absolute']").find("button").last().click();
    cy.contains("2024").should("be.visible");
  });

  it("closes picker when backdrop clicked", () => {
    cy.mount(<MonthNavigator {...defaultProps} />);
    cy.contains("March 2024").click();
    cy.contains("Jan").should("be.visible");

    // Click the backdrop (fixed inset-0 element)
    cy.get(".fixed.inset-0").click({ force: true });
    cy.contains("Jan").should("not.exist");
  });
});
