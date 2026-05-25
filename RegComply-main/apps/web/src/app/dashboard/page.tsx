"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { Building2, FileCheck, AlertTriangle, Clock, TrendingUp, ArrowRight } from "lucide-react";
import { StatCard } from "@/components/ui/stat-card";
import { SeverityBadge, StatusBadge, JurisdictionBadge } from "@/components/ui/badge";
import { api } from "@/lib/api";
import { formatDate, formatRelativeDate, cn, getRiskColor } from "@/lib/utils";
import type { DashboardSummary, DeadlineEntry, ChangeEntry, RiskMatrixEntry } from "@/types";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from "recharts";

const RISK_COLORS = { critical: "#f87171", high: "#fb923c", medium: "#fbbf24", low: "#34d399" };

export default function DashboardPage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [deadlines, setDeadlines] = useState<DeadlineEntry[]>([]);
  const [changes, setChanges] = useState<ChangeEntry[]>([]);
  const [riskMatrix, setRiskMatrix] = useState<RiskMatrixEntry[]>([]);

  useEffect(() => {
    api.getDashboard().then(setSummary).catch(() => {});
    api.getDeadlines(60).then(setDeadlines).catch(() => {});
    api.getChanges().then(setChanges).catch(() => {});
    api.getRiskMatrix().then(setRiskMatrix).catch(() => {});
  }, []);

  const riskData = summary ? Object.entries(summary.risk_distribution).map(([name, value]) => ({
    name: name.charAt(0).toUpperCase() + name.slice(1), value,
    color: RISK_COLORS[name as keyof typeof RISK_COLORS],
  })) : [];

  const jurisdictionData = summary ? Object.entries(summary.compliance_by_jurisdiction).map(([name, data]) => ({
    name, compliant: data.compliant || 0, non_compliant: data.non_compliant || 0,
    in_progress: data.in_progress || 0,
  })) : [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Dashboard</h1>
        <p className="text-slate-400 mt-1">Compliance overview across all entities and jurisdictions</p>
      </div>

      {/* Stat cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Total Entities" value={summary?.total_entities ?? "—"} icon={Building2} iconColor="text-blue-400" />
        <StatCard title="Compliance Rate" value={summary ? `${summary.compliance_rate}%` : "—"} icon={FileCheck} iconColor="text-emerald-400" />
        <StatCard title="Active Obligations" value={summary?.total_obligations ?? "—"} icon={TrendingUp} iconColor="text-violet-400" />
        <Link href="/deadlines">
          <StatCard title="Upcoming Deadlines" value={summary?.upcoming_deadlines ?? "—"} subtitle="Next 30 days" icon={Clock} iconColor="text-amber-400" />
        </Link>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-6">
          <h3 className="text-lg font-semibold text-white mb-4">Compliance by Jurisdiction</h3>
          {jurisdictionData.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={jurisdictionData}>
                <XAxis dataKey="name" tick={{ fill: "#94a3b8" }} />
                <YAxis tick={{ fill: "#94a3b8" }} />
                <Tooltip contentStyle={{ backgroundColor: "#1e293b", border: "1px solid #334155", borderRadius: "8px", color: "#f8fafc" }} />
                <Bar dataKey="compliant" fill="#34d399" name="Compliant" radius={[4, 4, 0, 0]} />
                <Bar dataKey="non_compliant" fill="#f87171" name="Non-Compliant" radius={[4, 4, 0, 0]} />
                <Bar dataKey="in_progress" fill="#60a5fa" name="In Progress" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[250px] flex items-center justify-center text-slate-500 text-sm">
              No compliance data yet. Add entities and assess obligations.
            </div>
          )}
        </div>

        <div className="bg-slate-900 rounded-xl border border-slate-800 p-6">
          <h3 className="text-lg font-semibold text-white mb-4">Risk Distribution</h3>
          {riskData.some(d => d.value > 0) ? (
            <ResponsiveContainer width="100%" height={250}>
              <PieChart>
                <Pie data={riskData} cx="50%" cy="50%" innerRadius={60} outerRadius={100} paddingAngle={4} dataKey="value" label={({ name, value }) => `${name}: ${value}`}>
                  {riskData.map((entry, i) => <Cell key={i} fill={entry.color} />)}
                </Pie>
                <Tooltip contentStyle={{ backgroundColor: "#1e293b", border: "1px solid #334155", borderRadius: "8px", color: "#f8fafc" }} />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[250px] flex items-center justify-center text-slate-500 text-sm">
              No risk data yet. Run auto-assessment on entities.
            </div>
          )}
        </div>
      </div>

      {/* Risk Matrix (multi-entity view) */}
      {riskMatrix.length > 0 && (
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-white">Entity Risk Matrix</h3>
            <Link href="/entities" className="text-sm text-blue-400 hover:text-blue-300 flex items-center gap-1 transition-colors">
              View all <ArrowRight className="h-3 w-3" />
            </Link>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-slate-800">
                  <th className="text-left px-4 py-2 text-xs font-medium text-slate-400 uppercase">Entity</th>
                  <th className="text-left px-4 py-2 text-xs font-medium text-slate-400 uppercase">Jurisdictions</th>
                  <th className="text-left px-4 py-2 text-xs font-medium text-slate-400 uppercase">Risk Score</th>
                  <th className="text-left px-4 py-2 text-xs font-medium text-slate-400 uppercase">Compliance</th>
                  <th className="text-left px-4 py-2 text-xs font-medium text-slate-400 uppercase">Obligations</th>
                  <th className="text-left px-4 py-2 text-xs font-medium text-slate-400 uppercase">Critical</th>
                </tr>
              </thead>
              <tbody>
                {riskMatrix.slice(0, 10).map((entry) => (
                  <tr key={entry.entity_id} className="border-b border-slate-800/50 hover:bg-slate-800/30 transition-colors">
                    <td className="px-4 py-3">
                      <Link href={`/entities/${entry.entity_id}`} className="text-sm font-medium text-white hover:text-blue-400 transition-colors">
                        {entry.entity_name}
                      </Link>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex gap-1">
                        {entry.jurisdictions.map((j) => <JurisdictionBadge key={j} jurisdiction={j} />)}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <span className={cn("text-sm font-bold", getRiskColor(entry.risk_score))}>
                        {Math.round(entry.risk_score)}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <div className="w-16 h-2 bg-slate-700 rounded-full overflow-hidden">
                          <div
                            className={cn("h-full rounded-full", entry.compliance_rate >= 70 ? "bg-emerald-400" : entry.compliance_rate >= 40 ? "bg-amber-400" : "bg-red-400")}
                            style={{ width: `${entry.compliance_rate}%` }}
                          />
                        </div>
                        <span className="text-xs text-slate-400">{entry.compliance_rate}%</span>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-sm text-slate-400">{entry.total_obligations}</td>
                    <td className="px-4 py-3">
                      {entry.critical_count > 0 ? (
                        <span className="text-sm font-medium text-red-400">{entry.critical_count}</span>
                      ) : (
                        <span className="text-sm text-slate-500">0</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Deadlines & Changes */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-white">Upcoming Deadlines</h3>
            <Link href="/deadlines" className="text-sm text-blue-400 hover:text-blue-300 flex items-center gap-1 transition-colors">
              View all <ArrowRight className="h-3 w-3" />
            </Link>
          </div>
          <div className="space-y-3">
            {deadlines.length === 0 && <p className="text-slate-500 text-sm">No upcoming deadlines</p>}
            {deadlines.slice(0, 6).map((d, i) => (
              <div key={i} className="flex items-center justify-between py-2 border-b border-slate-800 last:border-0">
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-medium text-white truncate">{d.obligation_title}</p>
                  <p className="text-xs text-slate-400">{d.entity_name}</p>
                </div>
                <div className="flex items-center gap-3 shrink-0 ml-4">
                  <SeverityBadge severity={d.severity} />
                  <span className={cn("text-sm font-medium",
                    d.days_remaining <= 7 ? "text-red-400" : d.days_remaining <= 14 ? "text-amber-400" : "text-slate-400")}>
                    {d.days_remaining}d
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-slate-900 rounded-xl border border-slate-800 p-6">
          <h3 className="text-lg font-semibold text-white mb-4">Recent Regulatory Changes</h3>
          <div className="space-y-3">
            {changes.length === 0 && <p className="text-slate-500 text-sm">No recent changes</p>}
            {changes.slice(0, 6).map((c) => (
              <div key={c.id} className="py-2 border-b border-slate-800 last:border-0">
                <div className="flex items-center gap-2 mb-1">
                  <SeverityBadge severity={c.impact_level} />
                  <StatusBadge status={c.change_type} />
                </div>
                <p className="text-sm font-medium text-white">{c.regulation_title}</p>
                <p className="text-xs text-slate-400 mt-0.5 line-clamp-2">{c.summary}</p>
                <p className="text-xs text-slate-500 mt-1">{formatRelativeDate(c.detected_at)}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
