import "./commands";

// Suppress React hydration mismatch errors (e.g. i18n locale, theme detection).
// In dev mode: "Hydration failed...", in prod build: "Minified React error #418"
Cypress.on("uncaught:exception", (err) => {
  if (err.message.includes("Hydration") || err.message.includes("#418")) return false;
  return true;
});
