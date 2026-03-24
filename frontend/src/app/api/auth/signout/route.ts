import { type NextRequest, NextResponse } from "next/server";
import { clearAuthCookies } from "@/lib/session";

export async function GET(request: NextRequest) {
  await clearAuthCookies();
  return NextResponse.redirect(new URL("/login", request.url));
}
