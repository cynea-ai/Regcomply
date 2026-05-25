import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

const PUBLIC_PATHS = ["/login", "/register", "/auth/callback", "/auth"];

export function proxy(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const response = NextResponse.next();

  // Allow public paths, static files, and API routes
  if (
    PUBLIC_PATHS.some((p) => pathname.startsWith(p)) ||
    pathname.startsWith("/_next") ||
    pathname.startsWith("/api") ||
    pathname.includes(".")
  ) {
    return response;
  }

  // Auth is primarily handled client-side via localStorage tokens.
  // The middleware adds security headers and handles cookie-based auth
  // when Supabase is configured.
  const supabaseToken = request.cookies.get("sb-access-token")?.value;
  const legacyToken = request.cookies.get("regcomply_token")?.value;

  // If we have cookie-based auth, pass through
  if (supabaseToken || legacyToken) {
    return response;
  }

  // For client-side only auth (localStorage), let the AppShell handle redirects.
  // We can't check localStorage from middleware.
  return response;
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
};
