"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { Search, BookOpen } from "lucide-react";
import { JurisdictionBadge, StatusBadge, Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import { cn } from "@/lib/utils";
import type { Regulation } from "@/types";

export default function RegulationsPage() {
  const [regulations, setRegulations] = useState<Regulation[]>([]);
  const [search, setSearch] = useState("");
  const [jurisdiction, setJurisdiction] = useState("");

  useEffect(() => {
    const params: Record<string, string> = { per_page: "50" };
    if (search) params.q = search;
    if (jurisdiction) params.jurisdiction = jurisdiction;
    api.getRegulations(params).then(r => setRegulations(r.items)).catch(() => {});
  }, [search, jurisdiction]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Regulatory Intelligence</h1>
        <p className="text-slate-400 mt-1">Browse regulations across US, UK, and EU jurisdictions</p>
      </div>

      <div className="flex gap-4">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-500" />
          <input type="text" placeholder="Search regulations..." value={search} onChange={e => setSearch(e.target.value)}
            className="w-full pl-10 pr-4 py-2.5 bg-slate-900 border border-slate-800 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500" />
        </div>
        <div className="flex gap-2">
          {["", "US", "UK", "EU"].map(j => (
            <button key={j} onClick={() => setJurisdiction(j)}
              className={cn("px-3 py-2 rounded-lg text-sm font-medium border transition-colors",
                jurisdiction === j ? "bg-blue-500/20 text-blue-400 border-blue-500/30" : "bg-slate-900 text-slate-400 border-slate-800 hover:border-slate-600")}>
              {j || "All"}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {regulations.map(reg => (
          <Link key={reg.id} href={`/regulations/${reg.id}`}
            className="bg-slate-900 rounded-xl border border-slate-800 p-5 hover:border-slate-700 transition-colors group">
            <div className="flex items-start justify-between mb-3">
              <JurisdictionBadge jurisdiction={reg.jurisdiction} />
              <StatusBadge status={reg.status} />
            </div>
            <h3 className="text-sm font-semibold text-white group-hover:text-blue-400 transition-colors line-clamp-2 mb-2">
              {reg.title}
            </h3>
            {reg.reference_number && (
              <p className="text-xs text-slate-500 mb-2">{reg.reference_number}</p>
            )}
            <p className="text-xs text-slate-400 line-clamp-3 mb-3">{reg.summary}</p>
            <div className="flex items-center justify-between text-xs text-slate-500">
              <span>{reg.source}</span>
              <div className="flex items-center gap-3">
                {reg.effective_date && <span>Effective: {formatDate(reg.effective_date)}</span>}
                <Badge variant="outline">{reg.obligation_count ?? 0} obligations</Badge>
              </div>
            </div>
            <div className="flex gap-1 mt-3 flex-wrap">
              {reg.sectors.slice(0, 3).map(s => (
                <span key={s} className="text-[10px] px-1.5 py-0.5 bg-slate-800 text-slate-400 rounded">{s.replace("_", " ")}</span>
              ))}
            </div>
          </Link>
        ))}
      </div>

      {regulations.length === 0 && (
        <div className="flex flex-col items-center justify-center py-16 text-slate-500">
          <BookOpen className="h-12 w-12 mb-3 opacity-50" />
          <p>No regulations found</p>
        </div>
      )}
    </div>
  );
}
