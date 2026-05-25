"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Shield, Building2, Globe, Factory, ArrowRight, ArrowLeft,
  Check, Loader2,
} from "lucide-react";
import { api } from "@/lib/api";
import { useAuthStore } from "@/lib/store";
import type { Jurisdiction, Industry } from "@/types";

type Step = "org" | "jurisdictions" | "industries" | "complete";

const STEPS: { key: Step; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { key: "org", label: "Organization", icon: Building2 },
  { key: "jurisdictions", label: "Jurisdictions", icon: Globe },
  { key: "industries", label: "Industries", icon: Factory },
];

export default function OnboardingPage() {
  const router = useRouter();
  const { user, setUser } = useAuthStore();
  const [step, setStep] = useState<Step>("org");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Form state
  const [orgName, setOrgName] = useState(user?.org_name || "");
  const [orgSlug, setOrgSlug] = useState("");

  // Reference data
  const [jurisdictions, setJurisdictions] = useState<Jurisdiction[]>([]);
  const [industries, setIndustries] = useState<Industry[]>([]);
  const [selectedJurisdictions, setSelectedJurisdictions] = useState<Set<string>>(new Set());
  const [selectedIndustries, setSelectedIndustries] = useState<Set<string>>(new Set());

  // Load reference data
  useEffect(() => {
    Promise.all([api.getJurisdictions(), api.getIndustries()])
      .then(([j, i]) => {
        setJurisdictions(j);
        setIndustries(i);
      })
      .catch(() => setError("Failed to load reference data"));
  }, []);

  // Auto-generate slug from org name
  useEffect(() => {
    setOrgSlug(
      orgName
        .toLowerCase()
        .replace(/[^a-z0-9\s-]/g, "")
        .replace(/\s+/g, "-")
        .replace(/-+/g, "-")
        .slice(0, 50)
    );
  }, [orgName]);

  const currentStepIndex = STEPS.findIndex((s) => s.key === step);

  const toggleJurisdiction = (id: string) => {
    setSelectedJurisdictions((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const toggleIndustry = (id: string) => {
    setSelectedIndustries((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const canProceed = (): boolean => {
    switch (step) {
      case "org":
        return orgName.trim().length >= 2;
      case "jurisdictions":
        return selectedJurisdictions.size > 0;
      case "industries":
        return selectedIndustries.size > 0;
      default:
        return false;
    }
  };

  const handleNext = () => {
    if (step === "org") setStep("jurisdictions");
    else if (step === "jurisdictions") setStep("industries");
    else if (step === "industries") handleComplete();
  };

  const handleBack = () => {
    if (step === "jurisdictions") setStep("org");
    else if (step === "industries") setStep("jurisdictions");
  };

  const handleComplete = async () => {
    setLoading(true);
    setError("");

    try {
      await api.completeOnboarding({
        org_name: orgName,
        slug: orgSlug,
        jurisdiction_ids: Array.from(selectedJurisdictions),
        industry_ids: Array.from(selectedIndustries),
      });

      // Refresh user data
      const updatedUser = await api.getMe();
      setUser(updatedUser);

      setStep("complete");
      // Redirect to dashboard after brief success screen
      setTimeout(() => router.push("/dashboard"), 2000);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to complete setup");
    } finally {
      setLoading(false);
    }
  };

  if (step === "complete") {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center p-4">
        <div className="text-center">
          <div className="h-16 w-16 bg-emerald-500/20 rounded-full flex items-center justify-center mx-auto mb-6">
            <Check className="h-8 w-8 text-emerald-400" />
          </div>
          <h1 className="text-2xl font-bold text-white mb-2">You&apos;re all set!</h1>
          <p className="text-slate-400 mb-6">
            Redirecting you to your dashboard...
          </p>
          <Loader2 className="h-5 w-5 text-blue-500 animate-spin mx-auto" />
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-950 flex flex-col">
      {/* Header */}
      <header className="border-b border-slate-800 px-6 py-4">
        <div className="flex items-center gap-3">
          <Shield className="h-7 w-7 text-blue-500" />
          <span className="text-lg font-semibold text-white">RegComply</span>
        </div>
      </header>

      <div className="flex-1 flex items-center justify-center p-4">
        <div className="w-full max-w-2xl">
          {/* Progress steps */}
          <div className="flex items-center justify-center mb-10">
            {STEPS.map((s, i) => {
              const isActive = s.key === step;
              const isComplete = i < currentStepIndex;
              return (
                <div key={s.key} className="flex items-center">
                  <div className="flex flex-col items-center">
                    <div
                      className={`h-10 w-10 rounded-full flex items-center justify-center border-2 transition-colors ${
                        isComplete
                          ? "bg-blue-500 border-blue-500 text-white"
                          : isActive
                          ? "border-blue-500 text-blue-400"
                          : "border-slate-700 text-slate-500"
                      }`}
                    >
                      {isComplete ? (
                        <Check className="h-5 w-5" />
                      ) : (
                        <s.icon className="h-5 w-5" />
                      )}
                    </div>
                    <span
                      className={`mt-2 text-xs font-medium ${
                        isActive ? "text-blue-400" : isComplete ? "text-white" : "text-slate-500"
                      }`}
                    >
                      {s.label}
                    </span>
                  </div>
                  {i < STEPS.length - 1 && (
                    <div
                      className={`w-16 sm:w-24 h-0.5 mx-2 mt-[-1rem] ${
                        i < currentStepIndex ? "bg-blue-500" : "bg-slate-700"
                      }`}
                    />
                  )}
                </div>
              );
            })}
          </div>

          {/* Step content */}
          <div className="bg-slate-900 rounded-xl border border-slate-800 p-6 sm:p-8">
            {step === "org" && (
              <div>
                <h2 className="text-xl font-semibold text-white mb-2">
                  Set up your organization
                </h2>
                <p className="text-slate-400 mb-6">
                  Tell us about your organization. This will be visible to all team members.
                </p>

                <div className="space-y-4">
                  <div>
                    <label htmlFor="onb-org-name" className="block text-sm font-medium text-slate-400 mb-1.5">
                      Organization name
                    </label>
                    <input
                      id="onb-org-name"
                      type="text"
                      value={orgName}
                      onChange={(e) => setOrgName(e.target.value)}
                      className="w-full px-4 py-2.5 bg-slate-800 border border-slate-700 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      placeholder="Meridian Law Partners"
                      autoFocus
                    />
                  </div>
                  <div>
                    <label htmlFor="onb-slug" className="block text-sm font-medium text-slate-400 mb-1.5">
                      URL slug
                    </label>
                    <div className="flex items-center">
                      <span className="text-slate-500 text-sm mr-2">regcomply.app/</span>
                      <input
                        id="onb-slug"
                        type="text"
                        value={orgSlug}
                        onChange={(e) => setOrgSlug(e.target.value)}
                        className="flex-1 px-4 py-2.5 bg-slate-800 border border-slate-700 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                        placeholder="meridian-law"
                      />
                    </div>
                  </div>
                </div>
              </div>
            )}

            {step === "jurisdictions" && (
              <div>
                <h2 className="text-xl font-semibold text-white mb-2">
                  Select your jurisdictions
                </h2>
                <p className="text-slate-400 mb-6">
                  Which regulatory jurisdictions does your organization operate in?
                  You can change this later in settings.
                </p>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  {jurisdictions.map((j) => {
                    const selected = selectedJurisdictions.has(j.id);
                    return (
                      <button
                        key={j.id}
                        onClick={() => toggleJurisdiction(j.id)}
                        className={`p-4 rounded-lg border-2 text-left transition-all ${
                          selected
                            ? "border-blue-500 bg-blue-500/10"
                            : "border-slate-700 bg-slate-800 hover:border-slate-600"
                        }`}
                      >
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-lg font-bold text-white">{j.code}</span>
                          {selected && (
                            <div className="h-5 w-5 bg-blue-500 rounded-full flex items-center justify-center">
                              <Check className="h-3 w-3 text-white" />
                            </div>
                          )}
                        </div>
                        <p className="text-sm text-slate-400">{j.name}</p>
                        <p className="text-xs text-slate-500">{j.region}</p>
                      </button>
                    );
                  })}
                </div>

                {jurisdictions.length === 0 && (
                  <div className="text-center py-8 text-slate-500">
                    <Globe className="h-8 w-8 mx-auto mb-2 opacity-50" />
                    <p>Loading jurisdictions...</p>
                  </div>
                )}
              </div>
            )}

            {step === "industries" && (
              <div>
                <h2 className="text-xl font-semibold text-white mb-2">
                  Select your industries
                </h2>
                <p className="text-slate-400 mb-6">
                  Which industries do your clients operate in?
                  This helps us show relevant regulations.
                </p>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {industries.map((i) => {
                    const selected = selectedIndustries.has(i.id);
                    return (
                      <button
                        key={i.id}
                        onClick={() => toggleIndustry(i.id)}
                        className={`p-4 rounded-lg border-2 text-left transition-all ${
                          selected
                            ? "border-blue-500 bg-blue-500/10"
                            : "border-slate-700 bg-slate-800 hover:border-slate-600"
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <span className="text-sm font-medium text-white">{i.name}</span>
                          {selected && (
                            <div className="h-5 w-5 bg-blue-500 rounded-full flex items-center justify-center">
                              <Check className="h-3 w-3 text-white" />
                            </div>
                          )}
                        </div>
                      </button>
                    );
                  })}
                </div>

                {industries.length === 0 && (
                  <div className="text-center py-8 text-slate-500">
                    <Factory className="h-8 w-8 mx-auto mb-2 opacity-50" />
                    <p>Loading industries...</p>
                  </div>
                )}
              </div>
            )}

            {/* Error */}
            {error && (
              <div role="alert" className="mt-4 text-sm text-red-400 bg-red-400/10 border border-red-400/20 rounded-lg px-4 py-2">
                {error}
              </div>
            )}

            {/* Navigation buttons */}
            <div className="flex items-center justify-between mt-8 pt-6 border-t border-slate-800">
              <button
                onClick={handleBack}
                disabled={step === "org"}
                className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-slate-400 hover:text-white disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
              >
                <ArrowLeft className="h-4 w-4" />
                Back
              </button>

              <div className="text-xs text-slate-500">
                Step {currentStepIndex + 1} of {STEPS.length}
              </div>

              <button
                onClick={handleNext}
                disabled={!canProceed() || loading}
                className="flex items-center gap-2 px-6 py-2.5 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed text-white text-sm font-medium rounded-lg transition-colors"
              >
                {loading ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : step === "industries" ? (
                  <>
                    Complete setup
                    <Check className="h-4 w-4" />
                  </>
                ) : (
                  <>
                    Continue
                    <ArrowRight className="h-4 w-4" />
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
