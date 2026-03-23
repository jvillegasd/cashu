import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { CategorySheet } from "@/components/categories/category-sheet";
import type { Category } from "@/types";

const F = { force: true } as const;

const categoryGroupsResponse = {
  items: [
    {
      id: 1, name: "Housing", description: "Housing expenses", treat_as_income: false, hidden: false,
      categories: [
        { id: 10, name: "Rent", description: "Monthly rent", treat_as_income: false, hidden: false, category_group_id: 1, created_at: "2024-01-01T00:00:00Z", updated_at: null },
      ],
      created_at: "2024-01-01T00:00:00Z", updated_at: null,
    },
    {
      id: 2, name: "Income", description: "", treat_as_income: true, hidden: false,
      categories: [
        { id: 20, name: "Salary", description: "", treat_as_income: true, hidden: false, category_group_id: 2, created_at: "2024-01-01T00:00:00Z", updated_at: null },
      ],
      created_at: "2024-01-01T00:00:00Z", updated_at: null,
    },
  ],
  total: 2, page: -1, page_size: 20, total_pages: 1, has_next: false, has_prev: false,
};

const Wrapper = ({ children }: { children: React.ReactNode }) => {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return <QueryClientProvider client={qc}>{children}</QueryClientProvider>;
};

describe("CategorySheet — Create Mode", () => {
  beforeEach(() => {
    cy.intercept("GET", "**/category-groups*", { body: categoryGroupsResponse }).as("getGroups");
    cy.intercept("POST", "**/categories", {
      statusCode: 201,
      body: { id: 99, name: "Groceries", description: "", treat_as_income: false, hidden: false, category_group_id: 1, created_at: "2024-01-01T00:00:00Z", updated_at: null },
    }).as("createCategory");
  });

  it("renders empty create form", () => {
    cy.mount(<Wrapper><CategorySheet open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.contains("Create Category").should("be.visible");
  });

  it("validates required name field", () => {
    cy.mount(<Wrapper><CategorySheet open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.contains("button", "Create Category").click(F);
    cy.contains("Category name is required").should("be.visible");
  });

  it("shows own settings when no group selected", () => {
    cy.mount(<Wrapper><CategorySheet open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.contains("Treat as Income").should("be.visible");
    cy.contains("Hide from Tracking").should("be.visible");
  });

  it("shows inherited settings when group selected", () => {
    cy.mount(<Wrapper><CategorySheet open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.wait("@getGroups");
    cy.get("select").select("1", F);
    cy.contains("Inherited from Housing").should("be.visible");
  });

  it("submits valid category", () => {
    cy.mount(<Wrapper><CategorySheet open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.wait("@getGroups");
    cy.get("input[placeholder*='Groceries']").type("Groceries", F);
    cy.get("select").select("1", F);
    cy.contains("button", "Create Category").click(F);
    cy.wait("@createCategory").its("request.body").should("deep.include", {
      name: "Groceries",
      category_group_id: 1,
    });
  });
});

describe("CategorySheet — Edit Mode", () => {
  const editCategory: Category = {
    id: 10, name: "Rent", description: "Monthly rent", treatAsIncome: false, hidden: false,
  };

  beforeEach(() => {
    cy.intercept("GET", "**/category-groups*", { body: categoryGroupsResponse }).as("getGroups");
    cy.intercept("PUT", "**/categories/10", { statusCode: 200, body: {} }).as("updateCategory");
  });

  it("pre-fills form with category data", () => {
    cy.mount(<Wrapper><CategorySheet open={true} onOpenChange={cy.stub()} category={editCategory} /></Wrapper>);
    cy.contains("Edit Category").should("be.visible");
    cy.get("input[placeholder*='Groceries']").should("have.value", "Rent");
  });

  it("submits update", () => {
    cy.mount(<Wrapper><CategorySheet open={true} onOpenChange={cy.stub()} category={editCategory} /></Wrapper>);
    cy.get("input[placeholder*='Groceries']").clear(F).type("Monthly Rent", F);
    cy.contains("button", "Update Category").click(F);
    cy.wait("@updateCategory").its("request.body").should("deep.include", { name: "Monthly Rent" });
  });
});
