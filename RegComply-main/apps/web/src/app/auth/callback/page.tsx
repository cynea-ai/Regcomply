"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Shield, Loader2 } from "lucide-react";
import { supabase } from "@/lib/supabase";
import { setToken } from "@/lib/api";
import { useAuthStore } from "@/lib/store";
import { api } from "@/lib/api";

export default function AuthCallbackPage() {
  const router = useRouter();
  const setAuth = useAuthStore((s) => s.setAuth);
  const [error, setError] = useState("");

  useEffect(() => {
    const handleCallback = async () => {
      try {
        const { data, error: supaError } = await supabase.auth.getSession();
        if (supaError) throw new Error(supaError.message);

        if (data.session) {
          setToken(data.session.access_token);

          try {
            const user = await api.getMe();
            setAuth(user, data.session.access_token);
            router.push(user.onboarding_completed ? "/dashboard" : "/onboarding");
          } catch {
            // User doesn't exist in our DB yet — create via register
            const metadata = data.session.user.user_metadata;
            await api.registerSupabase(
              metadata.org_name || "My Organization",
              data.session.user.email || "",
              metadata.name || "User",
              data.session.user.id,
            );
            const user = await api.getMe();
            setAuth(user, data.session.access_token);
            router.push("/onboarding");
          }
        } else {
          router.push("/login");
        }
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : "Authentication failed");
      }
    };

    handleCallback();
  }, [router, setAuth]);

  return (
    <div className="min-h-screen bg-slate-950 flex items-center justify-center p-4">
      <div className="text-center">
        <div className="flex items-center justify-center gap-3 mb-6">
          <Shield className="h-10 w-10 text-blue-500" />
          <h1 className="text-3xl font-bold text-white">RegComply</h1>
        </div>
        {error ? (
          <div className="bg-slate-900 rounded-xl border border-red-800 p-6 max-w-md">
            <p className="text-red-400 mb-4">{error}</p>
            <button
              onClick={() => router.push("/login")}
              className="text-sm text-blue-400 hover:text-blue-300 transition-colors"
            >
              Back to login
            </button>
          </div>
        ) : (
          <div className="flex flex-col items-center gap-3">
            <Loader2 className="h-8 w-8 text-blue-500 animate-spin" />
            <p className="text-slate-400">Completing sign in...</p>
          </div>
        )}
      </div>
    </div>
  );
}
