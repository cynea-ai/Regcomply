"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { Calendar, Clock, Loader2, AlertTriangle } from "lucide-react";
import { SeverityBadge, StatusBadge } from "@/components/ui/badge";
import { api } from "@/lib/api";
import { formatDate, cn } from "@/lib/utils";
import type { DeadlineEntry } from "@/types";

type TimeRange = "30" | "60" | "90";

export default function DeadlinesPage() {
  const [deadlines, setDeadlines] = useState<DeadlineEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [range, setRange] = useState<TimeRange>("30");

  useEffect(() => {
    setLoading(true);
    api.getDeadlines(Number(range))
      .then(setDeadlines)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [range]);

  // Group by week
  const grouped = deadlines.reduce<Record<string, DeadlineEntry[]>>((acc, d) => {
    const dueDate = new Date(d.due_date);
    const weekStart = new Date(dueDate);
    weekStart.setDate(dueDate.getDate() - dueDate.getDay());
    const key = weekStart.toISOString().split("T")[0];
    if (!acc[key]) acc[key] = [];
    acc[key].push(d);
    return acc;
  }, {});

  const overdue = deadlines.filter((d) => d.days_remaining < 0);
  const dueThisWeek = deadlines.filter((d) => d.days_remaining >= 0 && d.days_remaining <= 7);
  const dueThisMonth = deadlines.filter((d) => d.days_remaining > 7 && d.days_remaining <= 30);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Deadline Calendar</h1>
          <p className="text-slate-400 mt-1">
            {deadlines.length} upcoming deadline{deadlines.length !== 1 ? "s" : ""}
          </p>
        </div>

        <div className="flex gap-1 bg-slate-900 border border-slate-800 rounded-lg p-1">
          {(["30", "60", "90"] as TimeRange[]).map((r) => (
            <button
              key={r}
              onClick={() => setRange(r)}
              className={cn(
                "px-4 py-2 text-sm font-medium rounded-md transition-colors",
                range === r ? "bg-slate-800 text-white" : "text-slate-400 hover:text-white"
              )}
            >
              {r} days
            </button>
          ))}
        </div>
      </div>

      {/* Summary cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className={cn(
          "bg-slate-900 rounded-xl border p-4",
          overdue.length > 0 ? "border-red-500/30 bg-red-500/5" : "border-slate-800"
        )}>
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-lg bg-red-500/20 flex items-center justify-center">
              <AlertTriangle className="h-5 w-5 text-red-400" />
            </div>
            <div>
              <p className="text-2xl font-bold text-white">{overdue.length}</p>
              <p className="text-xs text-slate-400">Overdue</p>
            </div>
          </div>
        </div>
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-4">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-lg bg-amber-500/20 flex items-center justify-center">
              <Clock className="h-5 w-5 text-amber-400" />
            </div>
            <div>
              <p className="text-2xl font-bold text-white">{dueThisWeek.length}</p>
              <p className="text-xs text-slate-400">Due this week</p>
            </div>
          </div>
        </div>
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-4">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-lg bg-blue-500/20 flex items-center justify-center">
              <Calendar className="h-5 w-5 text-blue-400" />
            </div>
            <div>
              <p className="text-2xl font-bold text-white">{dueThisMonth.length}</p>
              <p className="text-xs text-slate-400">Due this month</p>
            </div>
          </div>
        </div>
      </div>

      {/* Deadline list */}
      {loading ? (
        <div className="flex items-center justify-center py-20">
          <Loader2 className="h-6 w-6 text-blue-500 animate-spin" />
        </div>
      ) : deadlines.length === 0 ? (
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-12 text-center">
          <Calendar className="h-12 w-12 text-slate-600 mx-auto mb-4" />
          <h2 className="text-lg font-semibold text-white mb-2">No upcoming deadlines</h2>
          <p className="text-slate-400 max-w-md mx-auto">
            All clear! No compliance deadlines due in the next {range} days.
          </p>
        </div>
      ) : (
        <div className="space-y-2">
          {deadlines.map((d) => (
            <div
              key={`${d.entity_id}-${d.obligation_id}`}
              className={cn(
                "bg-slate-900 rounded-lg border p-4 transition-colors hover:bg-slate-800/50",
                d.days_remaining < 0 ? "border-red-500/30 bg-red-500/5" :
                d.days_remaining <= 7 ? "border-amber-500/20" : "border-slate-800"
              )}
            >
              <div className="flex items-center justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <Link
                      href={`/entities/${d.entity_id}`}
                      className="text-xs text-blue-400 hover:text-blue-300 transition-colors"
                    >
                      {d.entity_name}
                    </Link>
                    <SeverityBadge severity={d.severity} />
                    <StatusBadge status={d.status} />
                  </div>
                  <p className="text-sm font-medium text-white truncate">{d.obligation_title}</p>
                </div>

                <div className="text-right shrink-0">
                  <p className={cn(
                    "text-sm font-bold",
                    d.days_remaining < 0 ? "text-red-400" :
                    d.days_remaining <= 7 ? "text-amber-400" :
                    d.days_remaining <= 14 ? "text-orange-400" : "text-slate-400"
                  )}>
                    {d.days_remaining < 0
                      ? `${Math.abs(d.days_remaining)}d overdue`
                      : d.days_remaining === 0
                      ? "Due today"
                      : `${d.days_remaining}d remaining`}
                  </p>
                  <p className="text-xs text-slate-500">{formatDate(d.due_date)}</p>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
