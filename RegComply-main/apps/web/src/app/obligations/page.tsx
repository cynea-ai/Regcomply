"use client";
import { useEffect, useState, useCallback } from "react";
import Link from "next/link";
import { FileText, Search, Filter, Loader2 } from "lucide-react";
import { JurisdictionBadge, SeverityBadge, Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";
import type { Obligation, PaginatedResponse } from "@/types";

export default function ObligationsPage() {
  const [data, setData] = useState<PaginatedResponse<Obligation> | null>(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [jurisdiction, setJurisdiction] = useState("");
  const [severity, setSeverity] = useState("");
  const [obligationType, setObligationType] = useState("");
  const [page, setPage] = useState(1);

  const loadData = useCallback(async () => {
    setLoading(true);
    const params: Record<string, string> = { page: String(page), per_page: "20" };
    if (search) params.q = search;
    if (jurisdiction) params.jurisdiction = jurisdiction;
    if (severity) params.severity = severity;
    if (obligationType) params.obligation_type = obligationType;

    try {
      const result = await api.getObligations(params);
      setData(result);
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  }, [search, jurisdiction, severity, obligationType, page]);

  useEffect(() => { loadData(); }, [loadData]);

  // Debounce search
  const [searchInput, setSearchInput] = useState("");
  useEffect(() => {
    const timer = setTimeout(() => { setSearch(searchInput); setPage(1); }, 300);
    return () => clearTimeout(timer);
  }, [searchInput]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Obligations</h1>
        <p className="text-slate-400 mt-1">
          {data ? `${data.total} obligation${data.total !== 1 ? "s" : ""} across all regulations` : "Loading..."}
        </p>
      </div>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-500" />
          <input
            type="text"
            placeholder="Search obligations..."
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            className="w-full pl-10 pr-4 py-2.5 bg-slate-900 border border-slate-800 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <div className="flex gap-2 flex-wrap">
          <select
            value={jurisdiction}
            onChange={(e) => { setJurisdiction(e.target.value); setPage(1); }}
            className="px-3 py-2 bg-slate-900 border border-slate-800 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="">All Jurisdictions</option>
            <option value="US">US</option>
            <option value="UK">UK</option>
            <option value="EU">EU</option>
          </select>

          <select
            value={severity}
            onChange={(e) => { setSeverity(e.target.value); setPage(1); }}
            className="px-3 py-2 bg-slate-900 border border-slate-800 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="">All Severities</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>

          <select
            value={obligationType}
            onChange={(e) => { setObligationType(e.target.value); setPage(1); }}
            className="px-3 py-2 bg-slate-900 border border-slate-800 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="">All Types</option>
            <option value="prescriptive">Prescriptive</option>
            <option value="prohibitive">Prohibitive</option>
            <option value="permissive">Permissive</option>
          </select>
        </div>
      </div>

      {/* Table */}
      <div className="bg-slate-900 rounded-xl border border-slate-800 overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center py-20">
            <Loader2 className="h-6 w-6 text-blue-500 animate-spin" />
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-slate-800">
                    <th className="text-left px-6 py-3 text-xs font-medium text-slate-400 uppercase">Obligation</th>
                    <th className="text-left px-6 py-3 text-xs font-medium text-slate-400 uppercase">Regulation</th>
                    <th className="text-left px-6 py-3 text-xs font-medium text-slate-400 uppercase">Jurisdiction</th>
                    <th className="text-left px-6 py-3 text-xs font-medium text-slate-400 uppercase">Type</th>
                    <th className="text-left px-6 py-3 text-xs font-medium text-slate-400 uppercase">Severity</th>
                    <th className="text-left px-6 py-3 text-xs font-medium text-slate-400 uppercase">Sectors</th>
                  </tr>
                </thead>
                <tbody>
                  {data?.items.map((obl) => (
                    <tr key={obl.id} className="border-b border-slate-800/50 hover:bg-slate-800/30 transition-colors">
                      <td className="px-6 py-4 max-w-xs">
                        <Link
                          href={`/obligations/${obl.id}`}
                          className="text-sm font-medium text-white hover:text-blue-400 transition-colors line-clamp-2"
                        >
                          {obl.title}
                        </Link>
                      </td>
                      <td className="px-6 py-4">
                        <span className="text-sm text-slate-400 truncate block max-w-[200px]">
                          {obl.regulation_title}
                        </span>
                      </td>
                      <td className="px-6 py-4">
                        {obl.regulation_jurisdiction && (
                          <JurisdictionBadge jurisdiction={obl.regulation_jurisdiction} />
                        )}
                      </td>
                      <td className="px-6 py-4">
                        <Badge variant="outline">{obl.obligation_type}</Badge>
                      </td>
                      <td className="px-6 py-4">
                        <SeverityBadge severity={obl.severity} />
                      </td>
                      <td className="px-6 py-4">
                        <div className="flex gap-1 flex-wrap">
                          {obl.applicable_sectors.slice(0, 2).map((s) => (
                            <span key={s} className="text-xs text-slate-500 bg-slate-800 px-2 py-0.5 rounded">
                              {s.replace("_", " ")}
                            </span>
                          ))}
                          {obl.applicable_sectors.length > 2 && (
                            <span className="text-xs text-slate-600">+{obl.applicable_sectors.length - 2}</span>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {(!data || data.items.length === 0) && (
              <div className="flex flex-col items-center justify-center py-16 text-slate-500">
                <FileText className="h-12 w-12 mb-3 opacity-50" />
                <p className="font-medium">No obligations found</p>
                <p className="text-sm mt-1">
                  {search || jurisdiction || severity
                    ? "Try adjusting your filters"
                    : "Obligations will appear after regulations are ingested"}
                </p>
              </div>
            )}

            {/* Pagination */}
            {data && data.pages > 1 && (
              <div className="flex items-center justify-between px-6 py-3 border-t border-slate-800">
                <p className="text-sm text-slate-400">
                  Showing {(page - 1) * 20 + 1}–{Math.min(page * 20, data.total)} of {data.total}
                </p>
                <div className="flex gap-2">
                  <button
                    onClick={() => setPage(Math.max(1, page - 1))}
                    disabled={page === 1}
                    className="px-3 py-1.5 bg-slate-800 text-sm text-white rounded disabled:opacity-30 hover:bg-slate-700 transition-colors"
                  >
                    Previous
                  </button>
                  <button
                    onClick={() => setPage(Math.min(data.pages, page + 1))}
                    disabled={page === data.pages}
                    className="px-3 py-1.5 bg-slate-800 text-sm text-white rounded disabled:opacity-30 hover:bg-slate-700 transition-colors"
                  >
                    Next
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
