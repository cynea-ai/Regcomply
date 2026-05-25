"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft, ExternalLink, FileText, Building2, Shield,
  Clock, AlertTriangle, Loader2,
} from "lucide-react";
import { JurisdictionBadge, SeverityBadge, Badge } from "@/components/ui/badge";
import { StatCard } from "@/components/ui/stat-card";
import { api } from "@/lib/api";
import { getStatusLabel, getStatusColor, formatDate } from "@/lib/utils";
import type { ObligationDetail } from "@/types";

export default function ObligationDetailPage() {
  const params = useParams();
  const id = params.id as string;
  const [obligation, setObligation] = useState<ObligationDetail | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getObligation(id)
      .then(setObligation)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <Loader2 className="h-6 w-6 text-blue-500 animate-spin" />
      </div>
    );
  }

  if (!obligation) {
    return (
      <div className="text-center py-20">
        <FileText className="h-12 w-12 text-slate-600 mx-auto mb-4" />
        <p className="text-slate-400">Obligation not found</p>
      </div>
    );
  }

  const breakdown = obligation.compliance_breakdown;
  const totalEntities = Object.values(breakdown).reduce((a, b) => a + b, 0);
  const compliantEntities = breakdown["compliant"] || 0;

  return (
    <div className="space-y-6 max-w-4xl">
      <Link href="/obligations" className="flex items-center gap-2 text-sm text-slate-400 hover:text-white transition-colors">
        <ArrowLeft className="h-4 w-4" /> Back to Obligations
      </Link>

      {/* Header */}
      <div>
        <div className="flex items-center gap-3 mb-2 flex-wrap">
          {obligation.regulation_jurisdiction && (
            <JurisdictionBadge jurisdiction={obligation.regulation_jurisdiction} />
          )}
          <SeverityBadge severity={obligation.severity} />
          <Badge variant="outline">{obligation.obligation_type}</Badge>
          {obligation.extraction_confidence != null && (
            <span className="text-xs text-slate-500">
              {Math.round(obligation.extraction_confidence * 100)}% confidence
            </span>
          )}
        </div>
        <h1 className="text-2xl font-bold text-white">{obligation.title}</h1>
        <p className="text-slate-400 mt-2">
          From: <span className="text-white">{obligation.regulation_title}</span>
          {obligation.regulation_reference && (
            <span className="text-slate-500"> ({obligation.regulation_reference})</span>
          )}
        </p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatCard
          title="Affected Entities"
          value={obligation.affected_entities}
          icon={Building2}
          iconColor="text-blue-400"
        />
        <StatCard
          title="Compliant"
          value={compliantEntities}
          subtitle={totalEntities > 0 ? `of ${totalEntities} entities` : undefined}
          icon={Shield}
          iconColor="text-emerald-400"
        />
        <StatCard
          title="Non-Compliant"
          value={breakdown["non_compliant"] || 0}
          icon={AlertTriangle}
          iconColor="text-red-400"
        />
      </div>

      {/* Compliance breakdown */}
      {totalEntities > 0 && (
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-6">
          <h2 className="text-lg font-semibold text-white mb-4">Compliance Status Across Entities</h2>
          <div className="flex gap-2 flex-wrap">
            {Object.entries(breakdown).map(([status, count]) => (
              <div
                key={status}
                className={`inline-flex items-center gap-2 px-3 py-2 rounded-lg border ${getStatusColor(status)}`}
              >
                <span className="text-sm font-medium">{getStatusLabel(status)}</span>
                <span className="text-lg font-bold">{count}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Description */}
      <div className="bg-slate-900 rounded-xl border border-slate-800 p-6">
        <h2 className="text-lg font-semibold text-white mb-3">Description</h2>
        <p className="text-slate-300 whitespace-pre-wrap leading-relaxed">{obligation.description}</p>
      </div>

      {/* Details grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-6">
          <h2 className="text-lg font-semibold text-white mb-4">Details</h2>
          <dl className="space-y-3">
            {obligation.addressee && (
              <div>
                <dt className="text-xs text-slate-500 uppercase">Addressee</dt>
                <dd className="text-sm text-white mt-0.5">{obligation.addressee}</dd>
              </div>
            )}
            {obligation.frequency && (
              <div>
                <dt className="text-xs text-slate-500 uppercase">Frequency</dt>
                <dd className="text-sm text-white mt-0.5">{obligation.frequency}</dd>
              </div>
            )}
            {obligation.deadline_rule && (
              <div>
                <dt className="text-xs text-slate-500 uppercase">Deadline Rule</dt>
                <dd className="text-sm text-white mt-0.5">{obligation.deadline_rule}</dd>
              </div>
            )}
            {obligation.source_section && (
              <div>
                <dt className="text-xs text-slate-500 uppercase">Source Section</dt>
                <dd className="text-sm text-white mt-0.5">{obligation.source_section}</dd>
              </div>
            )}
            <div>
              <dt className="text-xs text-slate-500 uppercase">Applicable Sectors</dt>
              <dd className="flex gap-1 flex-wrap mt-1">
                {obligation.applicable_sectors.length > 0
                  ? obligation.applicable_sectors.map((s) => (
                      <span key={s} className="text-xs bg-slate-800 text-slate-300 px-2 py-0.5 rounded">
                        {s.replace("_", " ")}
                      </span>
                    ))
                  : <span className="text-xs text-slate-500">All sectors</span>
                }
              </dd>
            </div>
          </dl>
        </div>

        <div className="bg-slate-900 rounded-xl border border-slate-800 p-6">
          <h2 className="text-lg font-semibold text-white mb-4">Regulation</h2>
          <dl className="space-y-3">
            <div>
              <dt className="text-xs text-slate-500 uppercase">Title</dt>
              <dd className="text-sm text-white mt-0.5">{obligation.regulation_title}</dd>
            </div>
            {obligation.regulation_reference && (
              <div>
                <dt className="text-xs text-slate-500 uppercase">Reference</dt>
                <dd className="text-sm text-white mt-0.5">{obligation.regulation_reference}</dd>
              </div>
            )}
            {obligation.regulation_url && (
              <div>
                <dt className="text-xs text-slate-500 uppercase">Source</dt>
                <dd className="mt-0.5">
                  <a
                    href={obligation.regulation_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-sm text-blue-400 hover:text-blue-300 inline-flex items-center gap-1 transition-colors"
                  >
                    View original <ExternalLink className="h-3 w-3" />
                  </a>
                </dd>
              </div>
            )}
            <div>
              <dt className="text-xs text-slate-500 uppercase">Created</dt>
              <dd className="text-sm text-slate-400 mt-0.5">{formatDate(obligation.created_at)}</dd>
            </div>
          </dl>
        </div>
      </div>

      {/* Source text */}
      {obligation.source_text && (
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-6">
          <h2 className="text-lg font-semibold text-white mb-3">Source Text</h2>
          <blockquote className="text-sm text-slate-400 italic border-l-2 border-slate-700 pl-4 whitespace-pre-wrap">
            {obligation.source_text}
          </blockquote>
        </div>
      )}
    </div>
  );
}
