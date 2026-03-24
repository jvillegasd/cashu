import "server-only";

import { cache } from "react";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";

const BACKEND_URL = process.env.BACKEND_URL || "http://localhost:8000";

const ACCESS_TOKEN_COOKIE = "access_token";
const REFRESH_TOKEN_COOKIE = "refreshToken";
const ACCESS_TOKEN_MAX_AGE = 86400; // 1 day
const REFRESH_TOKEN_MAX_AGE = 1814400; // 21 days

interface User {
  id: number;
  fullname: string;
  email: string;
  role: { id: number; name: string; detailed_name: string };
  tenant_id: number | null;
  email_verified_at: string | null;
}

// --- Cookie helpers ---

export async function setAuthCookies(accessToken: string, refreshToken: string) {
  const cookieStore = await cookies();

  cookieStore.set(ACCESS_TOKEN_COOKIE, accessToken, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge: ACCESS_TOKEN_MAX_AGE,
  });

  cookieStore.set(REFRESH_TOKEN_COOKIE, refreshToken, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge: REFRESH_TOKEN_MAX_AGE,
  });
}

export async function clearAuthCookies() {
  const cookieStore = await cookies();
  cookieStore.delete(ACCESS_TOKEN_COOKIE);
  cookieStore.delete(REFRESH_TOKEN_COOKIE);
}

export async function getAccessToken(): Promise<string | undefined> {
  const cookieStore = await cookies();
  return cookieStore.get(ACCESS_TOKEN_COOKIE)?.value;
}

export async function getRefreshToken(): Promise<string | undefined> {
  const cookieStore = await cookies();
  return cookieStore.get(REFRESH_TOKEN_COOKIE)?.value;
}

// --- Session verification (memoized per request) ---

export const verifySession = cache(async (): Promise<void> => {
  const accessToken = await getAccessToken();

  if (accessToken) {
    // Validate token by calling the backend
    const response = await fetch(`${BACKEND_URL}/auth/me`, {
      headers: { Authorization: `Bearer ${accessToken}` },
    });

    if (response.ok) return;
  }

  // Token missing or invalid — try refresh
  const refreshed = await refreshSession();
  if (refreshed) return;

  redirect("/login");
});

// --- User fetching (memoized per request) ---

export const getUser = cache(async (): Promise<User | null> => {
  try {
    await verifySession();
    const accessToken = await getAccessToken();

    const response = await fetch(`${BACKEND_URL}/auth/me`, {
      headers: { Authorization: `Bearer ${accessToken}` },
    });

    if (!response.ok) return null;
    return response.json();
  } catch {
    return null;
  }
});

// --- Token refresh ---

async function refreshSession(): Promise<boolean> {
  const refreshToken = await getRefreshToken();
  if (!refreshToken) return false;

  try {
    const response = await fetch(`${BACKEND_URL}/auth/tokens`, {
      method: "PUT",
      headers: {
        "Content-Type": "application/json",
        Cookie: `refreshToken=${refreshToken}`,
      },
    });

    if (!response.ok) return false;

    const data = await response.json();

    // Extract new refresh token from Set-Cookie header
    const setCookie = response.headers.get("set-cookie");
    let newRefreshToken = refreshToken;
    if (setCookie) {
      const match = setCookie.match(/refreshToken=([^;]+)/);
      if (match) newRefreshToken = match[1];
    }

    await setAuthCookies(data.access_token, newRefreshToken);
    return true;
  } catch {
    return false;
  }
}
