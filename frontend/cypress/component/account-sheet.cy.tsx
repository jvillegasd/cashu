import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AccountSheet } from "@/components/accounts/account-sheet";
import type { Account } from "@/types";

const F = { force: true } as const; // Sheet overlay covers elements

const Wrapper = ({ children }: { children: React.ReactNode }) => {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return <QueryClientProvider client={qc}>{children}</QueryClientProvider>;
};

const mockAccount: Account = {
  id: 1,
  name: "Main Checking",
  type: "cash",
  balance: 5200.50,
  currency: "USD",
  status: "active",
  isDefault: false,
  closedAt: null,
  lastUpdated: "2024-01-01",
};

describe("AccountSheet — Create Mode", () => {
  beforeEach(() => {
    cy.intercept("POST", "**/accounts", {
      statusCode: 201,
      body: { id: 99, name: "New Account", type: "cash", balance: 0, currency: "USD", status: "active", created_at: "2024-01-01T00:00:00Z", updated_at: null },
    }).as("createAccount");
  });

  it("renders create form with empty fields", () => {
    cy.mount(<Wrapper><AccountSheet open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.contains("Add Account").should("be.visible");
    cy.get("input[placeholder='e.g. Main Checking']").should("have.value", "");
  });

  it("does not show status section in create mode", () => {
    cy.mount(<Wrapper><AccountSheet open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.contains("Account Status").should("not.exist");
  });

  it("validates required fields", () => {
    cy.mount(<Wrapper><AccountSheet open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.contains("Save Account").click(F);
    cy.contains("Account name is required").should("be.visible");
  });

  it("submits valid form data", () => {
    cy.mount(<Wrapper><AccountSheet open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.get("input[placeholder='e.g. Main Checking']").type("New Savings", F);
    cy.get("input[placeholder='0.00']").type("1000", F);
    cy.contains("Save Account").click(F);
    cy.wait("@createAccount").its("request.body").should("deep.include", {
      name: "New Savings",
      balance: 1000,
    });
  });

  it("shows saving state on button", () => {
    cy.intercept("POST", "**/accounts", { statusCode: 201, body: { id: 99 }, delay: 1000 }).as("slowCreate");
    cy.mount(<Wrapper><AccountSheet open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.get("input[placeholder='e.g. Main Checking']").type("Test", F);
    cy.get("input[placeholder='0.00']").type("100", F);
    cy.contains("Save Account").click(F);
    cy.contains("Saving...").should("be.visible");
  });
});

describe("AccountSheet — Edit Mode", () => {
  beforeEach(() => {
    cy.intercept("PUT", "**/accounts/1", {
      statusCode: 200,
      body: { ...mockAccount, name: "Updated" },
    }).as("updateAccount");
  });

  it("renders edit form with pre-filled fields", () => {
    cy.mount(<Wrapper><AccountSheet open={true} onOpenChange={cy.stub()} account={mockAccount} /></Wrapper>);
    cy.contains("Update Account").should("be.visible");
    cy.get("input[placeholder='e.g. Main Checking']").should("have.value", "Main Checking");
  });

  it("shows status section in edit mode", () => {
    cy.mount(<Wrapper><AccountSheet open={true} onOpenChange={cy.stub()} account={mockAccount} /></Wrapper>);
    cy.contains("Account Status").should("be.visible");
  });

  it("pre-fills the balance from account", () => {
    cy.mount(<Wrapper><AccountSheet open={true} onOpenChange={cy.stub()} account={mockAccount} /></Wrapper>);
    cy.get("input[placeholder='0.00']").should("not.have.value", "");
  });
});
