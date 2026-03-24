import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AddTransactionSheet } from "@/components/transactions/add-transaction-sheet";

const F = { force: true } as const;

const Wrapper = ({ children }: { children: React.ReactNode }) => {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return <QueryClientProvider client={qc}>{children}</QueryClientProvider>;
};

describe("AddTransactionSheet", () => {
  beforeEach(() => {
    cy.intercept("GET", "**/category-groups*", { fixture: "category-groups.json" }).as("getGroups");
    cy.intercept("GET", "**/accounts*", { fixture: "accounts.json" }).as("getAccounts");
    cy.intercept("POST", "**/transactions", {
      statusCode: 201,
      body: { id: 99, date: "2024-03-15", payee: "Test", amount: -50, currency: "USD", notes: "", account_id: 1, category_id: 10, recurrent_id: null, account: { id: 1, name: "Main Checking" }, category: { id: 10, name: "Rent", treat_as_income: false, category_group: null }, created_at: "2024-01-01T00:00:00Z", updated_at: null },
    }).as("createTransaction");
  });

  it("renders the new transaction form", () => {
    cy.mount(<Wrapper><AddTransactionSheet open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.contains("New Transaction").should("be.visible");
    cy.get("input[placeholder='0.00']").should("be.visible");
  });

  it("defaults to expense type", () => {
    cy.mount(<Wrapper><AddTransactionSheet open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.contains("button", "Expense").should("be.visible");
    cy.contains("button", "Income").should("be.visible");
  });

  it("validates required fields", () => {
    cy.mount(<Wrapper><AddTransactionSheet open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.contains("Save Transaction").click(F);
    cy.contains("Enter a valid amount").should("be.visible");
  });

  it("validates payee is required", () => {
    cy.mount(<Wrapper><AddTransactionSheet open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.get("input[placeholder='0.00']").type("100", F);
    cy.get("input[type='date']").type("2024-03-15", F);
    cy.contains("Save Transaction").click(F);
    cy.contains("Payee is required").should("be.visible");
  });

  it("submits a valid expense transaction", () => {
    cy.mount(<Wrapper><AddTransactionSheet open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.wait(["@getGroups", "@getAccounts"]);

    cy.get("input[placeholder='0.00']").type("50", F);
    cy.get("input[type='date']").type("2024-03-15", F);
    cy.get("input[placeholder='Where did it go?']").type("Coffee Shop", F);
    cy.contains("Save Transaction").click(F);

    cy.wait("@createTransaction").its("request.body").should((body) => {
      expect(body.payee).to.equal("Coffee Shop");
      expect(body.amount).to.equal(-50);
    });
  });

  it("submits a valid income transaction", () => {
    cy.mount(<Wrapper><AddTransactionSheet open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.wait(["@getGroups", "@getAccounts"]);

    cy.contains("button", "Income").click(F);
    cy.get("input[placeholder='0.00']").type("5000", F);
    cy.get("input[type='date']").type("2024-03-01", F);
    cy.get("input[placeholder='Where did it go?']").type("ACME Corp", F);
    cy.contains("Save Transaction").click(F);

    cy.wait("@createTransaction").its("request.body").should((body) => {
      expect(body.amount).to.equal(5000);
    });
  });

  it("populates category and account dropdowns from API", () => {
    cy.mount(<Wrapper><AddTransactionSheet open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.wait(["@getGroups", "@getAccounts"]);
    cy.get("select").first().find("option").should("have.length.greaterThan", 1);
    cy.get("select").last().find("option").should("have.length.greaterThan", 1);
  });
});
