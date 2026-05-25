"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft, ExternalLink, BookOpen, FileText, Loader2,
} from "lucide-react";
import { JurisdictionBadge, StatusBadge, SeverityBadge, Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { Regulation, Obligation } from "@/types";

export default function RegulationDetailPage() {
  const params = useParams();
  const id = params.id as string;
  const [regulation, setRegulation] = useState<Regulation | null>(null);
  const [obligations, setObligations] = useState<Obligation[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      api.getRegulation(id),
      api.getRegulationObligations(id).catch(() => [] as Obligation[]),
    ])
      .then(([reg, obls]) => {
        if (cancelled) return;
        setRegulation(reg);
        setObligations(obls);
      })
      .catch(() => {})
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => { cancelled = true; };
  }, [id]);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <Loader2 className="h-6 w-6 text-blue-500 animate-spin" />
      </div>
    );
  }

  if (!regulation) {
    return (
      <div className="text-center py-20">
        <BookOpen className="h-12 w-12 text-slate-600 mx-auto mb-4" />
        <p className="text-slate-400">Regulation not found</p>
        <Link href="/regulations" className="text-sm text-blue-400 hover:text-blue-300 mt-3 inline-block">
          Back to Regulations
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-4xl">
      <Link href="/regulations" className="flex items-center gap-2 text-sm text-slate-400 hover:text-white transition-colors">
        <ArrowLeft className="h-4 w-4" /> Back to Regulations
      </Link>

      {/* Header */}
      <div>
        <div className="flex items-center gap-3 mb-2 flex-wrap">
          <JurisdictionBadge jurisdiction={regulation.jurisdiction} />
          <StatusBadge status={regulation.status} />
          <Badge variant="outline">{regulation.source}</Badge>
        </div>
        <h1 className="text-2xl font-bold text-white">{regulation.title}</h1>
        {regulation.reference_number && (
          <p className="text-sm text-slate-400 mt-1">{regulation.reference_number}</p>
        )}
      </div>

      {/* Metadata */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-6">
          <h2 className="text-lg font-semibold text-white mb-4">Details</h2>
          <dl className="space-y-3">
            <div>
              <dt className="text-xs text-slate-500 uppercase">Jurisdiction</dt>
              <dd className="text-sm text-white mt-0.5">{regulation.jurisdiction}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500 uppercase">Source</dt>
              <dd className="text-sm text-white mt-0.5">{regulation.source}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500 uppercase">Status</dt>
              <dd className="text-sm text-white mt-0.5">{regulation.status}</dd>
            </div>
            {regulation.effective_date && (
              <div>
                <dt className="text-xs text-slate-500 uppercase">Effective Date</dt>
                <dd className="text-sm text-white mt-0.5">{formatDate(regulation.effective_date)}</dd>
              </div>
            )}
            {regulation.last_amended && (
              <div>
                <dt className="text-xs text-slate-500 uppercase">Last Amended</dt>
                <dd className="text-sm text-white mt-0.5">{formatDate(regulation.last_amended)}</dd>
              </div>
            )}
            {regulation.url && (
              <div>
                <dt className="text-xs text-slate-500 uppercase">Source Link</dt>
                <dd className="mt-0.5">
                  <a
                    href={regulation.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-sm text-blue-400 hover:text-blue-300 inline-flex items-center gap-1 transition-colors"
                  >
                    View original <ExternalLink className="h-3 w-3" />
                  </a>
                </dd>
              </div>
            )}
          </dl>
        </div>

        <div className="bg-slate-900 rounded-xl border border-slate-800 p-6">
          <h2 className="text-lg font-semibold text-white mb-4">Applicable Sectors</h2>
          {regulation.sectors.length > 0 ? (
            <div className="flex gap-2 flex-wrap">
              {regulation.sectors.map((s) => (
                <span key={s} className="text-xs bg-slate-800 text-slate-300 px-2 py-1 rounded">
                  {s.replace("_", " ")}
                </span>
              ))}
            </div>
          ) : (
            <p className="text-sm text-slate-500">All sectors</p>
          )}
          <div className="mt-6 pt-6 border-t border-slate-800">
            <dt className="text-xs text-slate-500 uppercase">Obligations</dt>
            <dd className="text-2xl font-bold text-white mt-1">
              {regulation.obligation_count ?? obligations.length}
            </dd>
          </div>
        </div>
      </div>

      {/* Summary */}
      {regulation.summary && (
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-6">
          <h2 className="text-lg font-semibold text-white mb-3">Summary</h2>
          <p className="text-slate-300 whitespace-pre-wrap leading-relaxed">{regulation.summary}</p>
        </div>
      )}

      {/* Obligations */}
      <div className="bg-slate-900 rounded-xl border border-slate-800 p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-white">Obligations</h2>
          <span className="text-xs text-slate-500">{obligations.length} total</span>
        </div>
        {obligations.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-10 text-slate-500">
            <FileText className="h-10 w-10 mb-2 opacity-50" />
            <p className="text-sm">No obligations extracted yet</p>
          </div>
        ) : (
          <div className="space-y-2">
            {obligations.map((o) => (
              <Link
                key={o.id}
                href={`/obligations/${o.id}`}
                className="block rounded-lg border border-slate-800 bg-slate-950/40 p-4 hover:border-slate-700 transition-colors group"
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1 flex-wrap">
                      <SeverityBadge severity={o.severity} />
                      <Badge variant="outline">{o.obligation_type}</Badge>
                      {o.frequency && (
                        <span className="text-xs text-slate-500">{o.frequency}</span>
                      )}
                    </div>
                    <h3 className="text-sm font-medium text-white group-hover:text-blue-400 transition-colors line-clamp-2">
                      {o.title}
                    </h3>
                    {o.description && (
                      <p className="text-xs text-slate-400 mt-1 line-clamp-2">{o.description}</p>
                    )}
                  </div>
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>

      {/* Full text */}
      {regulation.full_text && (
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-6">
          <h2 className="text-lg font-semibold text-white mb-3">Full Text</h2>
          <div className="text-sm text-slate-300 whitespace-pre-wrap leading-relaxed max-h-96 overflow-y-auto">
            {regulation.full_text}
          </div>
        </div>
      )}
    </div>
  );
}
