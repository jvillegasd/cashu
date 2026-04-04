import "./commands";

// Suppress React hydration mismatch errors (e.g. i18n locale, theme detection).
// These are non-fatal client-side warnings, not test failures.
Cypress.on("uncaught:exception", (err) => {
  if (err.message.includes("Hydration")) return false;
  return true;
});
