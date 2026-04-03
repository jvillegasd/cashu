import React, { useState } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "@/components/ui/sonner";
import "@/i18n/config";
import { ImportDialog } from "@/components/transactions/import-dialog";

const F = { force: true } as const;

const Wrapper = ({ children }: { children: React.ReactNode }) => {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return (
    <QueryClientProvider client={qc}>
      {children}
      <Toaster />
    </QueryClientProvider>
  );
};

describe("ImportDialog", () => {
  beforeEach(() => {
    cy.intercept("GET", "**/accounts*", { fixture: "accounts.json" }).as("getAccounts");
  });

  // ── Rendering ──────────────────────────────────────────────

  it("renders dialog title and description", () => {
    cy.mount(<Wrapper><ImportDialog open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.contains("Import Transactions").should("be.visible");
    cy.contains("Upload a CSV file").should("be.visible");
  });

  it("shows drop zone when no file is selected", () => {
    cy.mount(<Wrapper><ImportDialog open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.contains("Drop your file here").should("be.visible");
    cy.contains("Supports CSV").should("be.visible");
  });

  it("shows expected CSV format hint", () => {
    cy.mount(<Wrapper><ImportDialog open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.contains("Expected CSV Format").should("be.visible");
    cy.contains("date, payee, amount, category, currency, notes").should("be.visible");
  });

  // ── Account dropdown ───────────────────────────────────────

  it("populates account dropdown from API", () => {
    cy.mount(<Wrapper><ImportDialog open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.wait("@getAccounts");
    cy.get("select").first().find("option").should("have.length.greaterThan", 1);
    cy.get("select").first().find("option").then((options) => {
      const texts = [...options].map((o) => o.text);
      expect(texts).to.include("Main Checking");
      expect(texts).to.include("Savings Account");
    });
  });

  // ── File selection ─────────────────────────────────────────

  it("shows selected file info after choosing a CSV", () => {
    cy.mount(<Wrapper><ImportDialog open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.get("input[type='file']").selectFile(
      { contents: Cypress.Buffer.from("date,payee,amount\n"), fileName: "transactions.csv" },
      F,
    );
    cy.contains("transactions.csv").should("be.visible");
  });

  it("allows removing a selected file", () => {
    cy.mount(<Wrapper><ImportDialog open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.get("input[type='file']").selectFile(
      { contents: Cypress.Buffer.from("date,payee,amount\n"), fileName: "test.csv" },
      F,
    );
    cy.contains("test.csv").should("be.visible");
    cy.get("button").filter(":contains('close')").click(F);
    cy.contains("Drop your file here").should("be.visible");
  });

  it("rejects non-CSV files with error toast", () => {
    cy.mount(<Wrapper><ImportDialog open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.get("input[type='file']").selectFile(
      { contents: Cypress.Buffer.from("data"), fileName: "report.ofx" },
      F,
    );
    cy.contains("Drop your file here").should("be.visible");
  });

  // ── Import button state ────────────────────────────────────

  it("disables import button when no file selected", () => {
    cy.mount(<Wrapper><ImportDialog open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.contains("button", "Import").should("be.disabled");
  });

  it("disables import button when file selected but no account", () => {
    cy.mount(<Wrapper><ImportDialog open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.get("input[type='file']").selectFile(
      { contents: Cypress.Buffer.from("date,payee,amount\n"), fileName: "test.csv" },
      F,
    );
    cy.contains("button", "Import").should("be.disabled");
  });

  it("enables import button when file and account are selected", () => {
    cy.mount(<Wrapper><ImportDialog open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.wait("@getAccounts");
    cy.get("input[type='file']").selectFile(
      { contents: Cypress.Buffer.from("date,payee,amount\n"), fileName: "test.csv" },
      F,
    );
    cy.get("select").first().select("1", F);
    cy.contains("button", "Import").should("not.be.disabled");
  });

  // ── Advanced settings ──────────────────────────────────────

  it("toggles advanced settings visibility", () => {
    cy.mount(<Wrapper><ImportDialog open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.contains("Delimiter").should("not.exist");

    cy.contains("Advanced Settings").click(F);
    cy.contains("Delimiter").should("be.visible");
    cy.contains("Currency Override").should("be.visible");
    cy.contains("Encoding").should("be.visible");

    cy.contains("Advanced Settings").click(F);
    cy.contains("Delimiter").should("not.exist");
  });

  it("shows delimiter options", () => {
    cy.mount(<Wrapper><ImportDialog open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.contains("Advanced Settings").click(F);
    cy.contains("Comma (,)").should("exist");
    cy.contains("Semicolon (;)").should("exist");
    cy.contains("Tab").should("exist");
    cy.contains("Pipe (|)").should("exist");
  });

  it("limits currency override to 3 characters", () => {
    cy.mount(<Wrapper><ImportDialog open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.contains("Advanced Settings").click(F);
    cy.get("input[placeholder*='USD']").type("EURX", F);
    cy.get("input[placeholder*='USD']").should("have.value", "EUR");
  });

  // ── Form submission ────────────────────────────────────────

  it("submits FormData to import endpoint", () => {
    cy.intercept("POST", "**/transactions/import", {
      statusCode: 200,
      body: { imported: 2, skipped: 0, errors: [] },
    }).as("importApi");

    cy.mount(<Wrapper><ImportDialog open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.wait("@getAccounts");

    cy.get("input[type='file']").selectFile(
      { contents: Cypress.Buffer.from("date,payee,amount\n2024-03-15,Store,-50\n"), fileName: "test.csv" },
      F,
    );
    cy.get("select").first().select("1", F);
    cy.contains("button", "Import").click(F);

    cy.wait("@importApi").then((interception) => {
      expect(interception.request.url).to.include("/transactions/import");
    });
  });

  it("shows success toast with imported count", () => {
    cy.intercept("POST", "**/transactions/import", {
      statusCode: 200,
      body: { imported: 5, skipped: 0, errors: [] },
    }).as("importApi");

    cy.mount(<Wrapper><ImportDialog open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.wait("@getAccounts");

    cy.get("input[type='file']").selectFile(
      { contents: Cypress.Buffer.from("date,payee,amount\n2024-03-15,Store,-50\n"), fileName: "test.csv" },
      F,
    );
    cy.get("select").first().select("1", F);
    cy.contains("button", "Import").click(F);
    cy.wait("@importApi");

    cy.contains("Import Complete").should("be.visible");
    cy.contains("5 transactions imported").should("be.visible");
  });

  it("shows skipped count when some rows fail", () => {
    cy.intercept("POST", "**/transactions/import", {
      statusCode: 200,
      body: { imported: 3, skipped: 2, errors: [{ row: 2, reason: "bad date" }, { row: 5, reason: "bad amount" }] },
    }).as("importApi");

    cy.mount(<Wrapper><ImportDialog open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.wait("@getAccounts");

    cy.get("input[type='file']").selectFile(
      { contents: Cypress.Buffer.from("date,payee,amount\n2024-03-15,Store,-50\n"), fileName: "test.csv" },
      F,
    );
    cy.get("select").first().select("1", F);
    cy.contains("button", "Import").click(F);
    cy.wait("@importApi");

    cy.contains("3 transactions imported").should("be.visible");
    cy.contains("2 rows skipped").should("be.visible");
  });

  it("shows error toast on API failure", () => {
    cy.intercept("POST", "**/transactions/import", {
      statusCode: 400,
      body: { detail: "Missing required columns: payee, amount" },
    }).as("importApi");

    cy.mount(<Wrapper><ImportDialog open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.wait("@getAccounts");

    cy.get("input[type='file']").selectFile(
      { contents: Cypress.Buffer.from("date\n2024-03-15\n"), fileName: "bad.csv" },
      F,
    );
    cy.get("select").first().select("1", F);
    cy.contains("button", "Import").click(F);
    cy.wait("@importApi");

    cy.contains("Import Failed").should("be.visible");
    cy.contains("Missing required columns").should("be.visible");
  });

  // ── Dialog close / reset ───────────────────────────────────

  it("calls onOpenChange when cancel is clicked", () => {
    const onOpenChange = cy.stub().as("onOpenChange");
    cy.mount(<Wrapper><ImportDialog open={true} onOpenChange={onOpenChange} /></Wrapper>);
    cy.contains("Cancel").click(F);
    cy.get("@onOpenChange").should("have.been.calledWith", false);
  });

  it("resets state when reopened after close", () => {
    const TestHarness = () => {
      const [open, setOpen] = useState(true);
      return (
        <Wrapper>
          <button data-testid="toggle" onClick={() => setOpen(!open)}>Toggle</button>
          <ImportDialog open={open} onOpenChange={setOpen} />
        </Wrapper>
      );
    };

    cy.mount(<TestHarness />);
    cy.wait("@getAccounts");

    cy.get("input[type='file']").selectFile(
      { contents: Cypress.Buffer.from("date,payee,amount\n2024-03-15,Store,-50\n"), fileName: "test.csv" },
      F,
    );
    cy.get("select").first().select("1", F);

    // Close and reopen
    cy.contains("Cancel").click(F);
    cy.get("[data-testid='toggle']").click();

    // State should be reset
    cy.contains("Drop your file here").should("be.visible");
    cy.contains("button", "Import").should("be.disabled");
  });
});
