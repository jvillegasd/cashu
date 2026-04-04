/**
 * Lightweight mock backend for Cypress e2e tests.
 *
 * Handles the server-side auth calls that Next.js makes during SSR
 * (which cy.intercept() cannot catch). All other API calls are
 * intercepted client-side by cy.stubApi().
 *
 * Usage: node cypress/support/mock-server.mjs
 */

import { createServer } from "node:http";
import { readFileSync } from "node:fs";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const fixturesDir = resolve(__dirname, "../fixtures");

function loadFixture(name) {
  return readFileSync(resolve(fixturesDir, name), "utf-8");
}

const user = loadFixture("user.json");
const PORT = 8000;

const server = createServer((req, res) => {
  res.setHeader("Content-Type", "application/json");

  // Auth endpoints needed for SSR
  if (req.url === "/auth/me") {
    res.writeHead(200);
    res.end(user);
    return;
  }

  if (req.url === "/auth/tokens" && req.method === "PUT") {
    res.writeHead(200);
    res.end(JSON.stringify({ access_token: "mock-access-token" }));
    return;
  }

  if (req.url?.startsWith("/auth/settings")) {
    res.writeHead(200);
    res.end(JSON.stringify({
      language: "en",
      budget_name: "My Budget",
      primary_currency: "USD",
      supported_currencies: ["USD"],
      currency_locale: "en-US",
      base_income: "expected",
      theme: "light",
      notify_payment_reminders: true,
      notify_transaction_events: true,
      notify_budget_alerts: true,
      notify_account_events: true,
      budget_alert_threshold_warning: 80,
      budget_alert_threshold_critical: 100,
    }));
    return;
  }

  // Fallback: return empty success for any other endpoint
  res.writeHead(200);
  res.end("{}");
});

server.listen(PORT, () => {
  console.log(`Mock backend running on http://localhost:${PORT}`);
});
