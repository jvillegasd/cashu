import { NextRequest, NextResponse } from "next/server";

const BACKEND_URL = process.env.BACKEND_URL || "http://localhost:8000";

async function proxyRequest(request: NextRequest) {
  const { pathname, search } = request.nextUrl;
  const backendPath = pathname.replace(/^\/api/, "");
  const url = `${BACKEND_URL}${backendPath}${search}`;

  const headers = new Headers();
  headers.set("content-type", request.headers.get("content-type") || "application/json");

  const authorization = request.headers.get("authorization");
  if (authorization) {
    headers.set("authorization", authorization);
  }

  // Forward the refresh token cookie to the backend
  const cookie = request.headers.get("cookie");
  if (cookie) {
    headers.set("cookie", cookie);
  }

  const body = request.method !== "GET" && request.method !== "HEAD"
    ? await request.text()
    : undefined;

  const backendResponse = await fetch(url, {
    method: request.method,
    headers,
    body: body || undefined,
  });

  const responseBody = await backendResponse.text();
  const response = new NextResponse(responseBody, {
    status: backendResponse.status,
    statusText: backendResponse.statusText,
  });

  // Forward response headers
  backendResponse.headers.forEach((value, key) => {
    // Forward Set-Cookie so the refresh token cookie is set on the same origin
    if (key.toLowerCase() === "set-cookie") {
      // Remove domain from cookie so it defaults to the frontend origin
      const cleanedCookie = value.replace(/;\s*Domain=[^;]*/i, "");
      response.headers.append("set-cookie", cleanedCookie);
    } else if (!["transfer-encoding", "content-encoding", "content-length"].includes(key.toLowerCase())) {
      response.headers.set(key, value);
    }
  });

  response.headers.set("content-type", backendResponse.headers.get("content-type") || "application/json");

  return response;
}

export async function GET(request: NextRequest) { return proxyRequest(request); }
export async function POST(request: NextRequest) { return proxyRequest(request); }
export async function PUT(request: NextRequest) { return proxyRequest(request); }
export async function PATCH(request: NextRequest) { return proxyRequest(request); }
export async function DELETE(request: NextRequest) { return proxyRequest(request); }
export async function OPTIONS(request: NextRequest) { return proxyRequest(request); }
