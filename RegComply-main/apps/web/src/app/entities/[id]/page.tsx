"use client";
import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft, Zap, FileCheck, AlertTriangle, Clock, Download,
  Pencil, X, Save, Loader2, Archive,
} from "lucide-react";
import { JurisdictionBadge, SeverityBadge, StatusBadge, Badge } from "@/components/ui/badge";
import { StatCard } from "@/components/ui/stat-card";
import { api } from "@/lib/api";
import { cn, formatDate, getStatusColor, getStatusLabel } from "@/lib/utils";
import type { Entity, ComplianceStatus } from "@/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function EntityDetailPage() {
  const params = useParams();
  const router = useRouter();
  const id = params.id as string;
  const [entity, setEntity] = useState<Entity | null>(null);
  const [compliance, setCompliance] = useState<ComplianceStatus[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [assessing, setAssessing] = useState(false);
  const [showEdit, setShowEdit] = useState(false);

  useEffect(() => {
    api.getEntity(id).then(setEntity).catch(() => {});
    loadCompliance();
  }, [id]);

  const loadCompliance = (filter?: string) => {
    const params: Record<string, string> = {};
    if (filter) params.status = filter;
    api.getEntityCompliance(id, params).then(setCompliance).catch(() => {});
  };

  const handleStatusChange = async (obligationId: string, newStatus: string) => {
    await api.updateCompliance(id, obligationId, { status: newStatus });
    loadCompliance(statusFilter);
    api.getEntity(id).then(setEntity);
  };

  const handleAssess = async () => {
    setAssessing(true);
    await api.assessEntity(id);
    loadCompliance(statusFilter);
    api.getEntity(id).then(setEntity);
    setAssessing(false);
  };

  const handleArchive = async () => {
    if (!confirm("Archive this entity? It will be hidden from the entity list.")) return;
    await api.deleteEntity(id);
    router.push("/entities");
  };

  if (!entity) {
    return (
      <div className="flex items-center justify-center py-20">
        <Loader2 className="h-6 w-6 text-blue-500 animate-spin" />
      </div>
    );
  }

  const compliant = compliance.filter(c => c.status === "compliant").length;
  const nonCompliant = compliance.filter(c => c.status === "non_compliant").length;
  const inProgress = compliance.filter(c => c.status === "in_progress").length;

  return (
    <div className="space-y-6">
      <Link href="/entities" className="flex items-center gap-2 text-sm text-slate-400 hover:text-white transition-colors">
        <ArrowLeft className="h-4 w-4" /> Back to Entities
      </Link>

      {/* Header */}
      <div className="flex items-start justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">{entity.name}</h1>
          <div className="flex items-center gap-2 mt-2 flex-wrap">
            <Badge variant="outline">{entity.entity_type.replace("_", " ")}</Badge>
            {entity.jurisdictions.map(j => <JurisdictionBadge key={j} jurisdiction={j} />)}
          </div>
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          <button
            onClick={() => setShowEdit(true)}
            className="flex items-center gap-2 px-3 py-2 border border-slate-700 text-slate-300 hover:text-white hover:bg-slate-800 rounded-lg text-sm transition-colors"
          >
            <Pencil className="h-4 w-4" /> Edit
          </button>
          <a
            href={`${API_URL}/api/entities/${id}/export/pdf`}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-2 px-3 py-2 border border-slate-700 text-slate-300 hover:text-white hover:bg-slate-800 rounded-lg text-sm transition-colors"
          >
            <Download className="h-4 w-4" /> Export PDF
          </a>
          <a
            href={`${API_URL}/api/entities/${id}/export/csv`}
            className="flex items-center gap-2 px-3 py-2 border border-slate-700 text-slate-300 hover:text-white hover:bg-slate-800 rounded-lg text-sm transition-colors"
          >
            <Download className="h-4 w-4" /> CSV
          </a>
          <button
            onClick={handleAssess}
            disabled={assessing}
            className="flex items-center gap-2 px-4 py-2 bg-violet-600 hover:bg-violet-700 disabled:opacity-50 text-white rounded-lg text-sm font-medium transition-colors"
          >
            <Zap className="h-4 w-4" /> {assessing ? "Assessing..." : "Auto-Assess"}
          </button>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <StatCard title="Total Obligations" value={compliance.length} icon={FileCheck} iconColor="text-blue-400" />
        <StatCard title="Compliant" value={compliant} icon={FileCheck} iconColor="text-emerald-400" />
        <StatCard title="Non-Compliant" value={nonCompliant} icon={AlertTriangle} iconColor="text-red-400" />
        <StatCard title="In Progress" value={inProgress} icon={Clock} iconColor="text-amber-400" />
      </div>

      {/* Filters */}
      <div className="flex gap-2 flex-wrap">
        {["", "compliant", "non_compliant", "partially_compliant", "in_progress", "not_assessed"].map(s => (
          <button key={s} onClick={() => { setStatusFilter(s); loadCompliance(s); }}
            className={cn("px-3 py-1.5 rounded-lg text-sm font-medium border transition-colors",
              statusFilter === s ? "bg-blue-500/20 text-blue-400 border-blue-500/30" : "bg-slate-800 text-slate-400 border-slate-700 hover:border-slate-600")}>
            {s ? getStatusLabel(s) : "All"}
          </button>
        ))}
      </div>

      {/* Compliance Matrix */}
      <div className="bg-slate-900 rounded-xl border border-slate-800 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-slate-800">
                <th className="text-left px-6 py-3 text-xs font-medium text-slate-400 uppercase">Obligation</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-slate-400 uppercase">Regulation</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-slate-400 uppercase">Severity</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-slate-400 uppercase">Status</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-slate-400 uppercase">Risk</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-slate-400 uppercase">Due Date</th>
              </tr>
            </thead>
            <tbody>
              {compliance.map((cs) => (
                <tr key={cs.id} className={cn("border-b border-slate-800/50 hover:bg-slate-800/30 transition-colors",
                  cs.status === "non_compliant" && "bg-red-500/5",
                  cs.status === "compliant" && "bg-emerald-500/5")}>
                  <td className="px-6 py-3">
                    <Link href={`/obligations/${cs.obligation_id}`} className="text-sm font-medium text-white hover:text-blue-400 transition-colors">
                      {cs.obligation_title}
                    </Link>
                  </td>
                  <td className="px-6 py-3">
                    <div className="flex items-center gap-1.5">
                      {cs.regulation_jurisdiction && <JurisdictionBadge jurisdiction={cs.regulation_jurisdiction} />}
                      <span className="text-xs text-slate-400 truncate max-w-[150px]">{cs.regulation_title}</span>
                    </div>
                  </td>
                  <td className="px-6 py-3">
                    <SeverityBadge severity={cs.obligation_severity || "medium"} />
                  </td>
                  <td className="px-6 py-3">
                    <select
                      value={cs.status}
                      onChange={(e) => handleStatusChange(cs.obligation_id, e.target.value)}
                      className={cn("text-xs font-medium rounded-md px-2 py-1 border bg-transparent focus:outline-none focus:ring-1 focus:ring-blue-500 cursor-pointer", getStatusColor(cs.status))}
                    >
                      {["not_assessed", "compliant", "partially_compliant", "non_compliant", "in_progress", "not_applicable"].map(s => (
                        <option key={s} value={s} className="bg-slate-800 text-white">{getStatusLabel(s)}</option>
                      ))}
                    </select>
                  </td>
                  <td className="px-6 py-3">
                    <span className={cn("text-sm font-medium",
                      cs.risk_score && cs.risk_score >= 80 ? "text-red-400" :
                      cs.risk_score && cs.risk_score >= 60 ? "text-orange-400" :
                      cs.risk_score && cs.risk_score >= 30 ? "text-amber-400" : "text-emerald-400")}>
                      {cs.risk_score ?? "—"}
                    </span>
                  </td>
                  <td className="px-6 py-3">
                    <span className="text-sm text-slate-400">{cs.due_date ? formatDate(cs.due_date) : "—"}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {compliance.length === 0 && (
          <div className="flex flex-col items-center justify-center py-16 text-slate-500">
            <FileCheck className="h-12 w-12 mb-3 opacity-50" />
            <p className="font-medium">No compliance data</p>
            <p className="text-sm mt-1">Click Auto-Assess to match obligations to this entity.</p>
          </div>
        )}
      </div>

      {/* Edit Modal */}
      {showEdit && (
        <EditEntityModal
          entity={entity}
          onClose={() => setShowEdit(false)}
          onSave={(updated) => {
            setEntity(updated);
            setShowEdit(false);
          }}
          onArchive={handleArchive}
        />
      )}
    </div>
  );
}

function EditEntityModal({
  entity,
  onClose,
  onSave,
  onArchive,
}: {
  entity: Entity;
  onClose: () => void;
  onSave: (entity: Entity) => void;
  onArchive: () => void;
}) {
  const [name, setName] = useState(entity.name);
  const [entityType, setEntityType] = useState(entity.entity_type);
  const [jurisdictions, setJurisdictions] = useState(entity.jurisdictions);
  const [sectors, setSectors] = useState(entity.sectors);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const toggle = (arr: string[], item: string) =>
    arr.includes(item) ? arr.filter(i => i !== item) : [...arr, item];

  const handleSave = async () => {
    setSaving(true);
    setError("");
    try {
      const updated = await api.updateEntity(entity.id, {
        name, entity_type: entityType, jurisdictions, sectors,
      });
      onSave(updated);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to save");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 w-full max-w-md max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-white">Edit Entity</h2>
          <button onClick={onClose} className="text-slate-400 hover:text-white"><X className="h-5 w-5" /></button>
        </div>

        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-400 mb-1">Name</label>
            <input value={name} onChange={e => setName(e.target.value)}
              className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white focus:ring-2 focus:ring-blue-500 focus:outline-none" />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-400 mb-1">Type</label>
            <select value={entityType} onChange={e => setEntityType(e.target.value)}
              className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white focus:ring-2 focus:ring-blue-500 focus:outline-none">
              {["corporation", "bank", "fintech", "fund", "mining_company", "insurer"].map(t => <option key={t} value={t}>{t.replace("_", " ")}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-400 mb-1">Jurisdictions</label>
            <div className="flex gap-2">
              {["US", "UK", "EU"].map(j => (
                <button key={j} onClick={() => setJurisdictions(toggle(jurisdictions, j))}
                  className={cn("px-3 py-1.5 rounded-lg text-sm font-medium border transition-colors",
                    jurisdictions.includes(j) ? "bg-blue-500/20 text-blue-400 border-blue-500/30" : "bg-slate-800 text-slate-400 border-slate-700")}>
                  {j}
                </button>
              ))}
            </div>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-400 mb-1">Sectors</label>
            <div className="flex flex-wrap gap-2">
              {["financial_services", "fintech", "payments", "mining", "data_protection", "technology"].map(s => (
                <button key={s} onClick={() => setSectors(toggle(sectors, s))}
                  className={cn("px-2.5 py-1 rounded-lg text-xs font-medium border transition-colors",
                    sectors.includes(s) ? "bg-blue-500/20 text-blue-400 border-blue-500/30" : "bg-slate-800 text-slate-400 border-slate-700")}>
                  {s.replace("_", " ")}
                </button>
              ))}
            </div>
          </div>
        </div>

        {error && (
          <div role="alert" className="mt-4 text-sm text-red-400 bg-red-400/10 border border-red-400/20 rounded-lg px-4 py-2">{error}</div>
        )}

        <div className="flex items-center justify-between mt-6 pt-4 border-t border-slate-800">
          <button
            onClick={onArchive}
            className="flex items-center gap-1 text-sm text-red-400 hover:text-red-300 transition-colors"
          >
            <Archive className="h-4 w-4" /> Archive
          </button>
          <div className="flex gap-3">
            <button onClick={onClose} className="px-4 py-2 text-sm text-slate-400 hover:text-white transition-colors">Cancel</button>
            <button onClick={handleSave} disabled={saving || !name}
              className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-sm font-medium rounded-lg transition-colors">
              {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
              Save
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
