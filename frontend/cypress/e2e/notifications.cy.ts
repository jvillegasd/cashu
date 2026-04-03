describe("Notifications", () => {
  beforeEach(() => {
    cy.stubApi();
    cy.setCookie("refreshToken", "test-refresh-token");

    cy.intercept("GET", "**/notifications/unread-count", { fixture: "unread-count.json" }).as("getUnreadCount");
    cy.intercept("GET", "**/notifications?*", { fixture: "notifications.json" }).as("getNotifications");
    cy.intercept("PATCH", "**/notifications/read", { statusCode: 200, body: { updated: 1 } }).as("markAllRead");
    cy.intercept("DELETE", "**/notifications/*", { statusCode: 204 }).as("deleteNotification");
    cy.intercept("DELETE", "**/notifications", { statusCode: 200, body: { deleted: 2 } }).as("deleteAllNotifications");
  });

  it("shows unread badge on bell icon", () => {
    cy.visit("/dashboard");
    cy.wait("@getUnreadCount");

    cy.contains("notifications").closest("button").find("span.bg-error").should("exist");
  });

  it("opens popover and displays notifications", () => {
    cy.visit("/dashboard");
    cy.wait("@getUnreadCount");

    cy.contains("notifications").closest("button").click();
    cy.wait("@getNotifications");

    cy.contains("Large expense: $750.00 at Best Buy").should("be.visible");
    cy.contains("Account 'Emergency Fund' created").should("be.visible");
    cy.contains("1 new").should("be.visible");
  });

  it("shows empty state when no notifications", () => {
    cy.intercept("GET", "**/notifications/unread-count", { body: { count: 0 } }).as("getUnreadCount");
    cy.intercept("GET", "**/notifications?*", { fixture: "notifications-empty.json" }).as("getNotifications");

    cy.visit("/dashboard");
    cy.wait("@getUnreadCount");

    cy.contains("notifications").closest("button").click();
    cy.wait("@getNotifications");

    cy.contains("No notifications yet").should("be.visible");
  });

  it("marks all notifications as read", () => {
    cy.visit("/dashboard");
    cy.wait("@getUnreadCount");

    cy.contains("notifications").closest("button").click();
    cy.wait("@getNotifications");

    cy.contains("Mark all as read").click();
    cy.wait("@markAllRead");
  });

  it("deletes a single notification", () => {
    cy.visit("/dashboard");
    cy.wait("@getUnreadCount");

    cy.contains("notifications").closest("button").click();
    cy.wait("@getNotifications");

    cy.contains("Large expense: $750.00 at Best Buy")
      .closest("[class*='flex items-start']")
      .find("button[aria-label='Delete notification']")
      .click();

    cy.wait("@deleteNotification").its("request.url").should("include", "/notifications/1");
  });

  it("deletes all notifications", () => {
    cy.visit("/dashboard");
    cy.wait("@getUnreadCount");

    cy.contains("notifications").closest("button").click();
    cy.wait("@getNotifications");

    cy.contains("Clear all").click();
    cy.wait("@deleteAllNotifications");
  });
});
