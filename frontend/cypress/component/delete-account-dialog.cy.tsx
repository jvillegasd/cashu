import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { DeleteAccountDialog } from "@/components/accounts/delete-account-dialog";
import type { Account } from "@/types";

const wrapper = ({ children }: { children: React.ReactNode }) => {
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

describe("DeleteAccountDialog", () => {
  beforeEach(() => {
    cy.intercept("DELETE", "**/accounts/1", { statusCode: 204 }).as("deleteAccount");
  });

  it("renders account name and balance", () => {
    cy.mount(
      wrapper({
        children: (
          <DeleteAccountDialog open={true} onOpenChange={cy.stub()} account={mockAccount} />
        ),
      }),
    );
    cy.contains("Delete Account?").should("be.visible");
    cy.contains("Main Checking").should("be.visible");
    cy.contains("$5,200.50").should("be.visible");
  });

  it("renders nothing when account is null", () => {
    cy.mount(
      wrapper({
        children: (
          <DeleteAccountDialog open={true} onOpenChange={cy.stub()} account={null} />
        ),
      }),
    );
    cy.contains("Delete Account?").should("not.exist");
  });

  it("calls onOpenChange when cancel clicked", () => {
    const onOpenChange = cy.stub().as("onOpenChange");
    cy.mount(
      wrapper({
        children: (
          <DeleteAccountDialog open={true} onOpenChange={onOpenChange} account={mockAccount} />
        ),
      }),
    );
    cy.contains("Cancel").click({ force: true });
    cy.get("@onOpenChange").should("have.been.calledWith", false);
  });

  it("calls delete API when delete clicked", () => {
    cy.mount(
      wrapper({
        children: (
          <DeleteAccountDialog open={true} onOpenChange={cy.stub()} account={mockAccount} />
        ),
      }),
    );
    cy.contains("button", "Delete").click({ force: true });
    cy.wait("@deleteAccount");
  });

  it("shows negative balance in error color", () => {
    const negativeAccount = { ...mockAccount, balance: -1500 };
    cy.mount(
      wrapper({
        children: (
          <DeleteAccountDialog open={true} onOpenChange={cy.stub()} account={negativeAccount} />
        ),
      }),
    );
    cy.contains("-$1,500.00").should("have.class", "text-error");
  });
});
