import "server-only";

import { cache } from "react";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { serverApi } from "@/lib/api-client";
import { ACCESS_TOKEN_COOKIE, REFRESH_TOKEN_COOKIE } from "@/lib/cookie-names";

export { ACCESS_TOKEN_COOKIE, REFRESH_TOKEN_COOKIE };

interface User {
  id: number;
  fullname: string;
  email: string;
  role: { id: number; name: string; detailed_name: string };
  permissions: string[];
  tenant_id: number | null;
  email_verified_at: string | null;
}

function getJwtExp(token: string): number | undefined {
  try {
    const payload = JSON.parse(
      atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))
    );
    return typeof payload.exp === "number" ? payload.exp : undefined;
  } catch {
    return undefined;
  }
}

// --- Cookie helpers ---

export async function setAuthCookies(
  accessToken: string,
  refreshToken: string,
  refreshTokenMaxAge?: number
) {
  const cookieStore = await cookies();
  const isProduction = process.env.NODE_ENV === "production";

  const exp = getJwtExp(accessToken);
  const accessTokenMaxAge = exp
    ? exp - Math.floor(Date.now() / 1000)
    : undefined;

  cookieStore.set(ACCESS_TOKEN_COOKIE, accessToken, {
    httpOnly: true,
    sameSite: "lax",
    secure: isProduction,
    path: "/",
    ...(accessTokenMaxAge !== undefined && { maxAge: accessTokenMaxAge }),
  });

  cookieStore.set(REFRESH_TOKEN_COOKIE, refreshToken, {
    httpOnly: true,
    sameSite: "lax",
    secure: isProduction,
    path: "/",
    ...(refreshTokenMaxAge !== undefined && { maxAge: refreshTokenMaxAge }),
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
    const response = await serverApi.raw("/auth/me", {
      headers: { Authorization: `Bearer ${accessToken}` },
    });

    if (response.ok) return;
  }

  const refreshed = await refreshSession();
  if (refreshed) return;

  redirect("/api/auth/signout");
});

// --- User fetching (memoized per request) ---

export const getUser = cache(async (): Promise<User | null> => {
  try {
    await verifySession();
    const accessToken = await getAccessToken();

    return await serverApi.get<User>("/auth/me", {
      headers: { Authorization: `Bearer ${accessToken}` },
    });
  } catch {
    return null;
  }
});

// --- User language (for SSR hydration consistency) ---

export const getUserLanguage = cache(async (): Promise<string> => {
  try {
    const accessToken = await getAccessToken();
    if (!accessToken) return "en";

    const settings = await serverApi.get<{ language?: string }>("/auth/settings", {
      headers: { Authorization: `Bearer ${accessToken}` },
    });
    return settings.language || "en";
  } catch {
    return "en";
  }
});

// --- Token refresh ---

async function refreshSession(): Promise<boolean> {
  const refreshToken = await getRefreshToken();
  if (!refreshToken) return false;

  try {
    const response = await serverApi.raw("/auth/tokens", {
      method: "PUT",
      headers: { Cookie: `refresh_token=${refreshToken}` },
    });

    if (!response.ok) return false;

    const data = await response.json();

    const setCookie = response.headers.get("set-cookie");
    let newRefreshToken = refreshToken;
    let refreshTokenMaxAge: number | undefined;
    if (setCookie) {
      const tokenMatch = setCookie.match(/refresh_token=([^;]+)/);
      if (tokenMatch) newRefreshToken = tokenMatch[1];
      const maxAgeMatch = setCookie.match(/Max-Age=(\d+)/i);
      if (maxAgeMatch) refreshTokenMaxAge = parseInt(maxAgeMatch[1], 10);
    }

    await setAuthCookies(data.access_token, newRefreshToken, refreshTokenMaxAge);
    return true;
  } catch {
    return false;
  }
}
