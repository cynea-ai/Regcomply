"use client";
import { useEffect, useState, useCallback } from "react";
import {
  Database, Play, Upload, RefreshCw, Loader2, Check,
  AlertTriangle, Clock, FileText, Globe, ChevronDown, ChevronUp,
} from "lucide-react";
import { api } from "@/lib/api";
import { useAuthStore } from "@/lib/store";
import { formatRelativeDate, cn } from "@/lib/utils";
import type { PipelineRun, PipelineStats } from "@/types";

type Tab = "dashboard" | "upload";

const SOURCES = [
  { id: "federal_register", label: "Federal Register (US)", icon: "US" },
  { id: "legislation_uk", label: "legislation.gov.uk (UK)", icon: "UK" },
  { id: "eurlex", label: "EUR-Lex (EU)", icon: "EU" },
];

export default function PipelinePage() {
  const { user } = useAuthStore();
  const [tab, setTab] = useState<Tab>("dashboard");

  if (user?.role !== "admin") {
    return (
      <div className="max-w-2xl">
        <h1 className="text-2xl font-bold text-white mb-4">Pipeline</h1>
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-8 text-center">
          <Database className="h-12 w-12 text-slate-500 mx-auto mb-4" />
          <p className="text-slate-400">Admin access required to manage the regulatory pipeline.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Regulatory Pipeline</h1>
        <p className="text-slate-400 mt-1">Ingest regulations, extract obligations, detect changes</p>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 bg-slate-900 border border-slate-800 rounded-lg p-1 w-fit">
        <button
          onClick={() => setTab("dashboard")}
          className={cn("flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-md transition-colors",
            tab === "dashboard" ? "bg-slate-800 text-white" : "text-slate-400 hover:text-white")}
        >
          <Database className="h-4 w-4" /> Dashboard
        </button>
        <button
          onClick={() => setTab("upload")}
          className={cn("flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-md transition-colors",
            tab === "upload" ? "bg-slate-800 text-white" : "text-slate-400 hover:text-white")}
        >
          <Upload className="h-4 w-4" /> Manual Upload
        </button>
      </div>

      {tab === "dashboard" && <PipelineDashboard />}
      {tab === "upload" && <ManualUpload />}
    </div>
  );
}

function PipelineDashboard() {
  const [stats, setStats] = useState<PipelineStats | null>(null);
  const [runs, setRuns] = useState<PipelineRun[]>([]);
  const [loading, setLoading] = useState(true);
  const [triggering, setTriggering] = useState<string | null>(null);
  const [expandedRun, setExpandedRun] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    try {
      const [s, r] = await Promise.all([api.getPipelineStats(), api.getPipelineRuns()]);
      setStats(s);
      setRuns(r);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadData(); }, [loadData]);

  const handleTrigger = async (source: string) => {
    setTriggering(source);
    try {
      await api.triggerPipeline(source);
      // Reload after a short delay
      setTimeout(loadData, 2000);
    } finally {
      setTriggering(null);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <Loader2 className="h-6 w-6 text-blue-500 animate-spin" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-4">
          <p className="text-xs text-slate-500 uppercase mb-1">Total Regulations</p>
          <p className="text-2xl font-bold text-white">{stats?.total_regulations ?? 0}</p>
          <div className="flex gap-3 mt-2">
            {stats && Object.entries(stats.regulations_by_jurisdiction).map(([j, c]) => (
              <span key={j} className="text-xs text-slate-400">{j}: {c}</span>
            ))}
          </div>
        </div>
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-4">
          <p className="text-xs text-slate-500 uppercase mb-1">Total Obligations</p>
          <p className="text-2xl font-bold text-white">{stats?.total_obligations ?? 0}</p>
        </div>
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-4">
          <p className="text-xs text-slate-500 uppercase mb-1">Pipeline Sources</p>
          <p className="text-2xl font-bold text-white">{SOURCES.length}</p>
          <p className="text-xs text-slate-400 mt-2">US, UK, EU + Manual</p>
        </div>
      </div>

      {/* Source triggers */}
      <div className="bg-slate-900 rounded-xl border border-slate-800 p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-white">Data Sources</h2>
          <button onClick={loadData} className="text-slate-400 hover:text-white transition-colors">
            <RefreshCw className="h-4 w-4" />
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          {SOURCES.map((source) => {
            const lastRun = stats?.last_runs[source.id];
            return (
              <div key={source.id} className="bg-slate-800/50 rounded-lg border border-slate-700 p-4">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-bold text-blue-400">{source.icon}</span>
                    <span className="text-sm font-medium text-white">{source.label.split(" (")[0]}</span>
                  </div>
                  {lastRun && (
                    <StatusDot status={lastRun.status} />
                  )}
                </div>

                {lastRun ? (
                  <div className="text-xs text-slate-400 space-y-1 mb-3">
                    <p>Last run: {formatRelativeDate(lastRun.started_at)}</p>
                    <p>{lastRun.regulations_fetched} fetched, {lastRun.obligations_extracted} extracted</p>
                  </div>
                ) : (
                  <p className="text-xs text-slate-500 mb-3">Never run</p>
                )}

                <button
                  onClick={() => handleTrigger(source.id)}
                  disabled={triggering === source.id}
                  className="w-full flex items-center justify-center gap-2 px-3 py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-sm font-medium rounded-lg transition-colors"
                >
                  {triggering === source.id ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Play className="h-4 w-4" />
                  )}
                  Run Pipeline
                </button>
              </div>
            );
          })}
        </div>
      </div>

      {/* Run history */}
      <div className="bg-slate-900 rounded-xl border border-slate-800">
        <div className="p-6 border-b border-slate-800">
          <h2 className="text-lg font-semibold text-white">Run History</h2>
        </div>

        {runs.length === 0 ? (
          <div className="p-8 text-center text-slate-500">
            <Clock className="h-8 w-8 mx-auto mb-2 opacity-50" />
            <p>No pipeline runs yet. Trigger a source above to start ingesting regulations.</p>
          </div>
        ) : (
          <div className="divide-y divide-slate-800">
            {runs.map((run) => (
              <div key={run.id}>
                <button
                  onClick={() => setExpandedRun(expandedRun === run.id ? null : run.id)}
                  className="w-full flex items-center justify-between p-4 px-6 hover:bg-slate-800/30 transition-colors text-left"
                >
                  <div className="flex items-center gap-4">
                    <StatusDot status={run.status} />
                    <div>
                      <p className="text-sm font-medium text-white">{run.source.replace("_", " ")}</p>
                      <p className="text-xs text-slate-500">{formatRelativeDate(run.started_at)}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-4">
                    <div className="text-right text-xs text-slate-400 hidden sm:block">
                      <p>{run.regulations_fetched} fetched, {run.regulations_new} new</p>
                      <p>{run.obligations_extracted} obligations, {run.changes_detected} changes</p>
                    </div>
                    {expandedRun === run.id ? <ChevronUp className="h-4 w-4 text-slate-400" /> : <ChevronDown className="h-4 w-4 text-slate-400" />}
                  </div>
                </button>

                {expandedRun === run.id && (
                  <div className="px-6 pb-4">
                    <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mb-4">
                      <Stat label="Fetched" value={run.regulations_fetched} />
                      <Stat label="New" value={run.regulations_new} />
                      <Stat label="Updated" value={run.regulations_updated} />
                      <Stat label="Obligations" value={run.obligations_extracted} />
                      <Stat label="Changes" value={run.changes_detected} />
                    </div>

                    {run.errors && run.errors.length > 0 && (
                      <div className="mb-3 p-3 bg-red-500/10 border border-red-500/20 rounded-lg">
                        <p className="text-xs text-red-400 font-medium mb-1">Errors:</p>
                        {run.errors.map((err, i) => (
                          <p key={i} className="text-xs text-red-300">{err}</p>
                        ))}
                      </div>
                    )}

                    {run.log && (
                      <pre className="text-xs text-slate-400 bg-slate-800 rounded-lg p-3 overflow-x-auto max-h-48 overflow-y-auto whitespace-pre-wrap">
                        {run.log}
                      </pre>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function ManualUpload() {
  const [title, setTitle] = useState("");
  const [text, setText] = useState("");
  const [jurisdiction, setJurisdiction] = useState("US");
  const [source, setSource] = useState("Manual Upload");
  const [sectors, setSectors] = useState<string[]>([]);
  const [extract, setExtract] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState<{ message: string; obligations_extracted: number } | null>(null);
  const [error, setError] = useState("");

  const toggleSector = (s: string) =>
    setSectors((prev) => prev.includes(s) ? prev.filter(x => x !== s) : [...prev, s]);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    setUploading(true);
    setError("");
    setResult(null);

    try {
      const res = await api.uploadRegulation({ title, text, jurisdiction, source, sectors, extract });
      setResult(res);
      setTitle("");
      setText("");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="max-w-3xl">
      <div className="bg-slate-900 rounded-xl border border-slate-800 p-6">
        <h2 className="text-lg font-semibold text-white mb-4">Upload Regulation</h2>
        <p className="text-sm text-slate-400 mb-6">
          Paste regulation text for AI-powered obligation extraction using Claude.
        </p>

        <form onSubmit={handleUpload} className="space-y-4">
          <div>
            <label htmlFor="reg-title" className="block text-sm font-medium text-slate-400 mb-1.5">
              Regulation Title
            </label>
            <input
              id="reg-title"
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="w-full px-4 py-2.5 bg-slate-800 border border-slate-700 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="e.g. Digital Operational Resilience Act (DORA)"
              required
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-400 mb-1.5">Jurisdiction</label>
              <select
                value={jurisdiction}
                onChange={(e) => setJurisdiction(e.target.value)}
                className="w-full px-3 py-2.5 bg-slate-800 border border-slate-700 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="US">United States</option>
                <option value="UK">United Kingdom</option>
                <option value="EU">European Union</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-400 mb-1.5">Source</label>
              <input
                type="text"
                value={source}
                onChange={(e) => setSource(e.target.value)}
                className="w-full px-4 py-2.5 bg-slate-800 border border-slate-700 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="e.g. European Parliament"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-400 mb-1.5">Sectors</label>
            <div className="flex flex-wrap gap-2">
              {["financial_services", "fintech", "data_protection", "technology", "mining", "payments", "crypto", "insurance"].map((s) => (
                <button
                  key={s}
                  type="button"
                  onClick={() => toggleSector(s)}
                  className={cn("px-2.5 py-1 rounded-lg text-xs font-medium border transition-colors",
                    sectors.includes(s) ? "bg-blue-500/20 text-blue-400 border-blue-500/30" : "bg-slate-800 text-slate-400 border-slate-700")}
                >
                  {s.replace("_", " ")}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label htmlFor="reg-text" className="block text-sm font-medium text-slate-400 mb-1.5">
              Regulation Text
            </label>
            <textarea
              id="reg-text"
              value={text}
              onChange={(e) => setText(e.target.value)}
              rows={12}
              className="w-full px-4 py-2.5 bg-slate-800 border border-slate-700 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 font-mono text-sm"
              placeholder="Paste the full regulation text here..."
              required
            />
            <p className="mt-1 text-xs text-slate-500">{text.length.toLocaleString()} characters</p>
          </div>

          <div className="flex items-center gap-2">
            <input
              type="checkbox"
              id="extract-toggle"
              checked={extract}
              onChange={(e) => setExtract(e.target.checked)}
              className="rounded border-slate-700 bg-slate-800 text-blue-500 focus:ring-blue-500"
            />
            <label htmlFor="extract-toggle" className="text-sm text-slate-400">
              Extract obligations using AI (requires Anthropic API key)
            </label>
          </div>

          {error && (
            <div role="alert" className="text-sm text-red-400 bg-red-400/10 border border-red-400/20 rounded-lg px-4 py-2">
              {error}
            </div>
          )}

          {result && (
            <div className="text-sm text-emerald-400 bg-emerald-400/10 border border-emerald-400/20 rounded-lg px-4 py-3">
              <p className="font-medium">{result.message}</p>
            </div>
          )}

          <button
            type="submit"
            disabled={uploading || !title || !text}
            className="flex items-center gap-2 px-6 py-2.5 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-sm font-medium rounded-lg transition-colors"
          >
            {uploading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Upload className="h-4 w-4" />
            )}
            {uploading ? "Uploading & Extracting..." : "Upload & Extract"}
          </button>
        </form>
      </div>
    </div>
  );
}

function StatusDot({ status }: { status: string }) {
  const colors: Record<string, string> = {
    completed: "bg-emerald-400",
    running: "bg-blue-400 animate-pulse",
    queued: "bg-amber-400",
    failed: "bg-red-400",
  };
  return <div className={cn("h-2.5 w-2.5 rounded-full", colors[status] || "bg-slate-400")} />;
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <div className="bg-slate-800 rounded-lg p-2 text-center">
      <p className="text-lg font-bold text-white">{value}</p>
      <p className="text-xs text-slate-500">{label}</p>
    </div>
  );
}
