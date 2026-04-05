import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";
import { ACCESS_TOKEN_COOKIE } from "@/lib/cookie-names";

const ENABLE_REGISTRATION = process.env.NEXT_PUBLIC_ENABLE_REGISTRATION === "true";

export default function proxy(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const hasSession = request.cookies.has(ACCESS_TOKEN_COOKIE);

  // Block register route when registration is disabled
  if (pathname.startsWith("/register") && !ENABLE_REGISTRATION) {
    return NextResponse.redirect(new URL("/login", request.url));
  }

  // Public paths — landing page, login, register, legal pages
  const publicPaths = ENABLE_REGISTRATION
    ? ["/login", "/register", "/privacy", "/terms"]
    : ["/login", "/privacy", "/terms"];

  if (publicPaths.some((p) => pathname.startsWith(p))) {
    if (hasSession) {
      return NextResponse.redirect(new URL("/dashboard", request.url));
    }
    return NextResponse.next();
  }

  // Landing page: public for visitors, redirect authenticated users to dashboard
  if (pathname === "/") {
    if (hasSession) {
      return NextResponse.redirect(new URL("/dashboard", request.url));
    }
    return NextResponse.next();
  }

  // Protected paths: redirect unauthenticated users to login
  if (!hasSession) {
    return NextResponse.redirect(new URL("/login", request.url));
  }

  // Admin paths: cookie presence checked here, role checked in layout
  if (pathname.startsWith("/admin")) {
    return NextResponse.next();
  }

  return NextResponse.next();
}

export const config = {
  matcher: [
    "/((?!_next/static|_next/image|favicon.ico|api).*)",
  ],
};
