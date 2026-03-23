import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

const ENABLE_REGISTRATION = process.env.NEXT_PUBLIC_ENABLE_REGISTRATION === "true";

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const hasRefreshToken = request.cookies.has("refreshToken");

  // Block register route when registration is disabled
  if (pathname.startsWith("/register") && !ENABLE_REGISTRATION) {
    return NextResponse.redirect(new URL("/login", request.url));
  }

  // Authenticated users on public pages → redirect to dashboard
  const publicPaths = ENABLE_REGISTRATION ? ["/login", "/register"] : ["/login"];
  if (publicPaths.some((p) => pathname.startsWith(p))) {
    if (hasRefreshToken) {
      return NextResponse.redirect(new URL("/", request.url));
    }
  }

  // Protected pages without cookie: allow through — AuthProvider handles
  // the auth check client-side via GET /auth/me and redirects to /login
  // if the session is invalid.
  return NextResponse.next();
}

export const config = {
  matcher: [
    "/((?!_next/static|_next/image|favicon.ico|api).*)",
  ],
};
