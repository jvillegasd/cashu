"use server";

import { redirect } from "next/navigation";
import { setAuthCookies, clearAuthCookies } from "@/lib/session";

const BACKEND_URL = process.env.BACKEND_URL || "http://localhost:8000";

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
    const response = await fetch(`${BACKEND_URL}/auth/tokens`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });

    if (!response.ok) {
      return { error: "Invalid email or password" };
    }

    const data = await response.json();

    // Extract refresh token from Set-Cookie header
    const setCookie = response.headers.get("set-cookie");
    let refreshToken = data.refresh_token;
    if (setCookie) {
      const match = setCookie.match(/refreshToken=([^;]+)/);
      if (match) refreshToken = match[1];
    }

    await setAuthCookies(data.access_token, refreshToken);
  } catch {
    return { error: "Something went wrong. Please try again." };
  }

  redirect("/");
}

export async function logout(): Promise<void> {
  try {
    const { getAccessToken, getRefreshToken } = await import("@/lib/session");
    const accessToken = await getAccessToken();
    const refreshToken = await getRefreshToken();

    await fetch(`${BACKEND_URL}/auth/tokens`, {
      method: "DELETE",
      headers: {
        ...(accessToken && { Authorization: `Bearer ${accessToken}` }),
        Cookie: `refreshToken=${refreshToken || ""}`,
      },
    });
  } catch {
    // Ignore — token may already be expired
  }

  await clearAuthCookies();
  redirect("/login");
}
