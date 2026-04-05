"use server";

import { redirect } from "next/navigation";
import { serverApi } from "@/lib/api-client";
import {
  setAuthCookies,
  clearAuthCookies,
  getAccessToken,
  getRefreshToken,
} from "@/lib/session";

export interface LoginState {
  error?: string;
}

export async function login(
  _prevState: LoginState | undefined,
  formData: FormData
): Promise<LoginState> {
  const email = formData.get("email") as string;
  const password = formData.get("password") as string;

  if (!email || !password) {
    return { error: "Email and password are required" };
  }

  try {
    const response = await serverApi.raw("/auth/tokens", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });

    if (response.status === 429) {
      const retryAfter = response.headers.get("retry-after") || "60";
      return { error: `Too many login attempts. Please try again in ${retryAfter} seconds.` };
    }

    if (!response.ok) {
      return { error: "Invalid email or password" };
    }

    const data = await response.json();

    const setCookie = response.headers.get("set-cookie");
    let refreshToken = data.refresh_token;
    let refreshTokenMaxAge: number | undefined;
    if (setCookie) {
      const tokenMatch = setCookie.match(/refresh_token=([^;]+)/);
      if (tokenMatch) refreshToken = tokenMatch[1];
      const maxAgeMatch = setCookie.match(/Max-Age=(\d+)/i);
      if (maxAgeMatch) refreshTokenMaxAge = parseInt(maxAgeMatch[1], 10);
    }

    await setAuthCookies(data.access_token, refreshToken, refreshTokenMaxAge);
  } catch {
    return { error: "Something went wrong. Please try again." };
  }

  redirect("/dashboard");
}

export async function logout(): Promise<void> {
  try {
    const accessToken = await getAccessToken();
    const refreshToken = await getRefreshToken();

    await serverApi.raw("/auth/tokens", {
      method: "DELETE",
      headers: {
        ...(accessToken && { Authorization: `Bearer ${accessToken}` }),
        Cookie: `refresh_token=${refreshToken || ""}`,
      },
    });
  } catch {
    // Ignore — token may already be expired
  }

  await clearAuthCookies();
  redirect("/login");
}
