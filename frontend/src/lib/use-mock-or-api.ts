/**
 * Feature flag to switch between mock data and real API.
 *
 * Set NEXT_PUBLIC_USE_API=true in .env.local to enable API calls.
 * When false (default), components use mock data from lib/mock-data.ts.
 *
 * This allows incremental migration: wire one page at a time,
 * test it against the running backend, then flip the flag.
 */
export const USE_API = process.env.NEXT_PUBLIC_USE_API === "true";

/** Set NEXT_PUBLIC_ENABLE_REGISTRATION=true to show register page and link. */
export const ENABLE_REGISTRATION = process.env.NEXT_PUBLIC_ENABLE_REGISTRATION === "true";
