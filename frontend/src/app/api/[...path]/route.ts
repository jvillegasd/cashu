import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";

const BACKEND_URL = process.env.BACKEND_URL || "http://localhost:8000";

async function proxyRequest(request: NextRequest) {
  const { pathname, search } = request.nextUrl;
  const backendPath = pathname.replace(/^\/api/, "");
  const url = `${BACKEND_URL}${backendPath}${search}`;

  const cookieStore = await cookies();
  const accessToken = cookieStore.get("access_token")?.value;
  const refreshToken = cookieStore.get("refreshToken")?.value;

  const headers = new Headers();
  headers.set("content-type", request.headers.get("content-type") || "application/json");

  if (accessToken) {
    headers.set("authorization", `Bearer ${accessToken}`);
  }

  if (refreshToken) {
    headers.set("cookie", `refreshToken=${refreshToken}`);
  }

  const body =
    request.method !== "GET" && request.method !== "HEAD"
      ? await request.text()
      : undefined;

  let backendResponse = await fetch(url, {
    method: request.method,
    headers,
    body: body || undefined,
  });

  // If 401 and we have a refresh token, try to refresh
  if (backendResponse.status === 401 && refreshToken) {
    const refreshResponse = await fetch(`${BACKEND_URL}/auth/tokens`, {
      method: "PUT",
      headers: {
        "Content-Type": "application/json",
        Cookie: `refreshToken=${refreshToken}`,
      },
    });

    if (refreshResponse.ok) {
      const refreshData = await refreshResponse.json();
      const newAccessToken = refreshData.access_token;

      // Extract new refresh token from response
      let newRefreshToken = refreshToken;
      const setCookieHeader = refreshResponse.headers.get("set-cookie");
      if (setCookieHeader) {
        const match = setCookieHeader.match(/refreshToken=([^;]+)/);
        if (match) newRefreshToken = match[1];
      }

      // Retry original request with new token
      headers.set("authorization", `Bearer ${newAccessToken}`);
      backendResponse = await fetch(url, {
        method: request.method,
        headers,
        body: body || undefined,
      });

      // Build response and set new cookies
      const responseBody = await backendResponse.text();
      const response = new NextResponse(responseBody, {
        status: backendResponse.status,
        statusText: backendResponse.statusText,
      });

      forwardHeaders(backendResponse, response);

      response.cookies.set("access_token", newAccessToken, {
        httpOnly: true,
        sameSite: "lax",
        secure: process.env.NODE_ENV === "production",
        path: "/",
        maxAge: 86400,
      });

      response.cookies.set("refreshToken", newRefreshToken, {
        httpOnly: true,
        sameSite: "lax",
        secure: process.env.NODE_ENV === "production",
        path: "/",
        maxAge: 1814400,
      });

      return response;
    }
  }

  // Normal response (no refresh needed)
  const responseBody = await backendResponse.text();
  const response = new NextResponse(responseBody, {
    status: backendResponse.status,
    statusText: backendResponse.statusText,
  });

  forwardHeaders(backendResponse, response);

  return response;
}

function forwardHeaders(from: Response, to: NextResponse) {
  const skipHeaders = new Set([
    "transfer-encoding",
    "content-encoding",
    "content-length",
    "set-cookie",
  ]);

  from.headers.forEach((value, key) => {
    if (!skipHeaders.has(key.toLowerCase())) {
      to.headers.set(key, value);
    }
  });

  to.headers.set(
    "content-type",
    from.headers.get("content-type") || "application/json"
  );
}

export async function GET(request: NextRequest) { return proxyRequest(request); }
export async function POST(request: NextRequest) { return proxyRequest(request); }
export async function PUT(request: NextRequest) { return proxyRequest(request); }
export async function PATCH(request: NextRequest) { return proxyRequest(request); }
export async function DELETE(request: NextRequest) { return proxyRequest(request); }
export async function OPTIONS(request: NextRequest) { return proxyRequest(request); }
