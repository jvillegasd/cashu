import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";
import { serverApi } from "@/lib/api-client";
import { ACCESS_TOKEN_COOKIE, REFRESH_TOKEN_COOKIE } from "@/lib/cookie-names";
import { setAuthCookies } from "@/lib/session";

async function proxyRequest(request: NextRequest) {
  const { pathname, search } = request.nextUrl;
  const backendPath = pathname.replace(/^\/api/, "") + search;

  const cookieStore = await cookies();
  const accessToken = cookieStore.get(ACCESS_TOKEN_COOKIE)?.value;
  const refreshToken = cookieStore.get(REFRESH_TOKEN_COOKIE)?.value;

  const headers: Record<string, string> = {};

  if (accessToken) {
    headers["authorization"] = `Bearer ${accessToken}`;
  }

  if (refreshToken) {
    headers["cookie"] = `refresh_token=${refreshToken}`;
  }

  const contentType = request.headers.get("content-type") || "";
  const isMultipart = contentType.includes("multipart/form-data");

  let body: BodyInit | undefined;
  if (request.method !== "GET" && request.method !== "HEAD") {
    body = isMultipart
      ? new Uint8Array(await request.arrayBuffer())
      : await request.text();
  }

  if (isMultipart) {
    headers["content-type"] = contentType;
  }

  let backendResponse = await serverApi.raw(backendPath, {
    method: request.method,
    headers,
    body: body || undefined,
  });

  // If 401 and we have a refresh token, try to refresh
  if (backendResponse.status === 401 && refreshToken) {
    const refreshResponse = await serverApi.raw("/auth/tokens", {
      method: "PUT",
      headers: { Cookie: `refresh_token=${refreshToken}` },
    });

    if (refreshResponse.ok) {
      const refreshData = await refreshResponse.json();
      const newAccessToken = refreshData.access_token;

      let newRefreshToken = refreshToken;
      let refreshTokenMaxAge: number | undefined;
      const setCookieHeader = refreshResponse.headers.get("set-cookie");
      if (setCookieHeader) {
        const tokenMatch = setCookieHeader.match(/refresh_token=([^;]+)/);
        if (tokenMatch) newRefreshToken = tokenMatch[1];
        const maxAgeMatch = setCookieHeader.match(/Max-Age=(\d+)/i);
        if (maxAgeMatch) refreshTokenMaxAge = parseInt(maxAgeMatch[1], 10);
      }

      // Retry original request with new token
      headers["authorization"] = `Bearer ${newAccessToken}`;
      backendResponse = await serverApi.raw(backendPath, {
        method: request.method,
        headers,
        body: body || undefined,
      });

      await setAuthCookies(newAccessToken, newRefreshToken, refreshTokenMaxAge);

      const responseBody = await readResponseBody(backendResponse);
      const response = new NextResponse(responseBody, {
        status: backendResponse.status,
        statusText: backendResponse.statusText,
      });

      forwardHeaders(backendResponse, response);

      return response;
    }
  }

  if (backendResponse.status === 204) {
    return new NextResponse(null, { status: 204 });
  }

  const responseBody = await readResponseBody(backendResponse);
  const response = new NextResponse(responseBody, {
    status: backendResponse.status,
    statusText: backendResponse.statusText,
  });

  forwardHeaders(backendResponse, response);

  return response;
}

function isBinaryResponse(response: Response): boolean {
  const ct = response.headers.get("content-type") || "";
  return ct.includes("application/zip") || ct.includes("application/octet-stream");
}

async function readResponseBody(response: Response): Promise<BodyInit> {
  if (isBinaryResponse(response)) {
    return await response.arrayBuffer();
  }
  return await response.text();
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
