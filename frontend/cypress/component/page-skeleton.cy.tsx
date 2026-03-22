import { TableSkeleton, QueryError } from "@/components/shared/page-skeleton";

describe("TableSkeleton", () => {
  it("renders default 5 skeleton rows", () => {
    cy.mount(<TableSkeleton />);
    cy.get(".animate-pulse").should("have.length", 5);
  });

  it("renders custom number of rows", () => {
    cy.mount(<TableSkeleton rows={10} />);
    cy.get(".animate-pulse").should("have.length", 10);
  });

  it("renders the header bar", () => {
    cy.mount(<TableSkeleton />);
    cy.get(".bg-surface-container-low\\/30").should("exist");
  });
});

describe("QueryError", () => {
  it("renders error message", () => {
    cy.mount(<QueryError message="Something went wrong" />);
    cy.contains("Something went wrong").should("be.visible");
  });

  it("renders error icon", () => {
    cy.mount(<QueryError message="Error" />);
    cy.get(".material-symbols-outlined").should("contain.text", "error");
  });

  it("renders retry button when onRetry provided", () => {
    const onRetry = cy.stub().as("retryHandler");
    cy.mount(<QueryError message="Failed" onRetry={onRetry} />);
    cy.contains("Retry").should("be.visible").click();
    cy.get("@retryHandler").should("have.been.calledOnce");
  });

  it("does not render retry button when onRetry omitted", () => {
    cy.mount(<QueryError message="Failed" />);
    cy.contains("Retry").should("not.exist");
  });
});
