"use client";
import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { Sidebar } from "./sidebar";
import { useAuthStore, useUIStore } from "@/lib/store";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Bell, Menu } from "lucide-react";
import { FeedbackWidget } from "@/components/ui/feedback-widget";

const PUBLIC_PATHS = ["/login", "/register", "/auth/callback", "/auth"];

const PAGE_TITLES: Record<string, string> = {
  copilot: "AI Copilot",
};

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, setAuth, setUser, token } = useAuthStore();
  const { sidebarCollapsed, setSidebarCollapsed } = useUIStore();
  const [alertCount, setAlertCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const isPublicPath = PUBLIC_PATHS.some((p) => pathname.startsWith(p));

  useEffect(() => {
    if (isPublicPath) {
      setLoading(false);
      return;
    }

    if (!token) {
      router.push("/login");
      return;
    }

    if (!user) {
      api
        .getMe()
        .then((u) => {
          setAuth(u, token);

          // Redirect to onboarding if not completed (except if already there)
          if (!u.onboarding_completed && !pathname.startsWith("/onboarding")) {
            router.push("/onboarding");
          }
          setLoading(false);
        })
        .catch(() => {
          localStorage.removeItem("regcomply_token");
          router.push("/login");
        });
    } else {
      // Redirect to onboarding if not completed
      if (!user.onboarding_completed && !pathname.startsWith("/onboarding")) {
        router.push("/onboarding");
      }
      setLoading(false);
    }

    api.getAlertCount().then((r) => setAlertCount(r.count)).catch(() => {});
  }, [token, user, router, setAuth, pathname, isPublicPath, setUser]);

  // Close mobile menu on route change
  useEffect(() => {
    setMobileMenuOpen(false);
  }, [pathname]);

  // Public pages render without shell
  if (isPublicPath) return <>{children}</>;

  // Show loading skeleton
  if (loading || !token) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="h-8 w-8 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
          <p className="text-sm text-slate-400">Loading...</p>
        </div>
      </div>
    );
  }

  // Onboarding page has its own layout
  if (pathname.startsWith("/onboarding")) {
    return <>{children}</>;
  }

  return (
    <div className="min-h-screen bg-slate-950">
      {/* Mobile overlay */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-40 lg:hidden"
          onClick={() => setMobileMenuOpen(false)}
        />
      )}

      {/* Sidebar */}
      <div
        className={cn(
          "lg:block",
          mobileMenuOpen ? "block" : "hidden"
        )}
      >
        <Sidebar onClose={() => setMobileMenuOpen(false)} />
      </div>

      {/* Main content area */}
      <div
        className={cn(
          "transition-all duration-200",
          sidebarCollapsed ? "lg:ml-16" : "lg:ml-60"
        )}
      >
        {/* Header */}
        <header className="sticky top-0 z-30 h-16 border-b border-slate-800 bg-slate-950/80 backdrop-blur-sm flex items-center justify-between px-4 sm:px-6">
          <div className="flex items-center gap-3">
            {/* Mobile menu button */}
            <button
              onClick={() => setMobileMenuOpen(true)}
              className="lg:hidden text-slate-400 hover:text-white transition-colors"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <h1 className="text-lg font-semibold text-white capitalize">
              {PAGE_TITLES[pathname.split("/")[1]] ?? (pathname.split("/")[1] || "Dashboard")}
            </h1>
          </div>

          <div className="flex items-center gap-4">
            {/* Alert bell */}
            <button
              onClick={() => router.push("/alerts")}
              className="relative text-slate-400 hover:text-white transition-colors"
              aria-label={`Notifications${alertCount > 0 ? ` (${alertCount} unread)` : ""}`}
            >
              <Bell className="h-5 w-5" />
              {alertCount > 0 && (
                <span className="absolute -top-1 -right-1 h-4 w-4 bg-red-500 rounded-full text-[10px] font-bold flex items-center justify-center text-white">
                  {alertCount > 9 ? "9+" : alertCount}
                </span>
              )}
            </button>

            {/* User avatar (mobile) */}
            <div className="lg:hidden">
              <div className="h-8 w-8 rounded-full bg-blue-500/20 flex items-center justify-center text-blue-400 text-sm font-medium">
                {user?.name?.charAt(0) || "U"}
              </div>
            </div>
          </div>
        </header>

        {/* Main content */}
        <main className="p-4 sm:p-6">{children}</main>
      </div>

      {/* Beta feedback widget */}
      <FeedbackWidget />
    </div>
  );
}
