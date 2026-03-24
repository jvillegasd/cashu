import "server-only";

import { cache } from "react";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { jwtVerify, type JWTPayload } from "jose";

const BACKEND_URL = process.env.BACKEND_URL || "http://localhost:8000";
const JWT_SECRET = process.env.JWT_SECRET || "test-secret-key-for-testing-only";

const ACCESS_TOKEN_COOKIE = "access_token";
const REFRESH_TOKEN_COOKIE = "refreshToken";
const ACCESS_TOKEN_MAX_AGE = 86400; // 1 day
const REFRESH_TOKEN_MAX_AGE = 1814400; // 21 days

interface Session {
  userId: number;
  isAuth: true;
}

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

// --- JWT decode ---

async function decodeJWT(token: string): Promise<JWTPayload | null> {
  try {
    const secret = new TextEncoder().encode(JWT_SECRET);
    const { payload } = await jwtVerify(token, secret, {
      algorithms: ["HS256"],
    });
    return payload;
  } catch {
    return null;
  }
}

// --- Session verification (memoized per request) ---

export const verifySession = cache(async (): Promise<Session> => {
  const accessToken = await getAccessToken();

  if (accessToken) {
    const payload = await decodeJWT(accessToken);
    if (payload?.sub) {
      return { userId: Number(payload.sub), isAuth: true };
    }
  }

  // Token missing or expired — try refresh
  const refreshed = await refreshSession();
  if (refreshed) {
    return refreshed;
  }

  redirect("/login");
});

// --- User fetching (memoized per request) ---

export const getUser = cache(async (): Promise<User | null> => {
  try {
    const session = await verifySession();
    const accessToken = await getAccessToken();

    const response = await fetch(`${BACKEND_URL}/auth/me`, {
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
    });

    if (!response.ok) return null;
    return response.json();
  } catch {
    return null;
  }
});

// --- Token refresh ---

async function refreshSession(): Promise<Session | null> {
  const refreshToken = await getRefreshToken();
  if (!refreshToken) return null;

  try {
    const response = await fetch(`${BACKEND_URL}/auth/tokens`, {
      method: "PUT",
      headers: {
        "Content-Type": "application/json",
        Cookie: `refreshToken=${refreshToken}`,
      },
    });

    if (!response.ok) return null;

    const data = await response.json();

    // Extract new refresh token from Set-Cookie header
    const setCookie = response.headers.get("set-cookie");
    let newRefreshToken = refreshToken;
    if (setCookie) {
      const match = setCookie.match(/refreshToken=([^;]+)/);
      if (match) newRefreshToken = match[1];
    }

    await setAuthCookies(data.access_token, newRefreshToken);

    const payload = await decodeJWT(data.access_token);
    if (payload?.sub) {
      return { userId: Number(payload.sub), isAuth: true };
    }
  } catch {
    // Refresh failed
  }

  return null;
}
