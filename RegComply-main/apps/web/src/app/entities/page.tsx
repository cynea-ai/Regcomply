"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { Plus, Building2, Search } from "lucide-react";
import { JurisdictionBadge, Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";
import { cn, getRiskColor } from "@/lib/utils";
import type { Entity } from "@/types";

export default function EntitiesPage() {
  const [entities, setEntities] = useState<Entity[]>([]);
  const [search, setSearch] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const [newEntity, setNewEntity] = useState({ name: "", entity_type: "corporation", jurisdictions: [] as string[], sectors: [] as string[] });

  useEffect(() => {
    const params: Record<string, string> = {};
    if (search) params.q = search;
    api.getEntities(params).then((r) => setEntities(r.items)).catch(() => {});
  }, [search]);

  const handleCreate = async () => {
    try {
      await api.createEntity(newEntity);
      setShowCreate(false);
      setNewEntity({ name: "", entity_type: "corporation", jurisdictions: [], sectors: [] });
      api.getEntities().then((r) => setEntities(r.items));
    } catch {}
  };

  const toggleArrayItem = (arr: string[], item: string) =>
    arr.includes(item) ? arr.filter(i => i !== item) : [...arr, item];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Entities</h1>
          <p className="text-slate-400 mt-1">Manage compliance for client entities</p>
        </div>
        <button
          onClick={() => setShowCreate(true)}
          className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition-colors"
        >
          <Plus className="h-4 w-4" /> Add Entity
        </button>
      </div>

      {/* Search */}
      <div className="relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-500" />
        <input
          type="text" placeholder="Search entities..."
          value={search} onChange={(e) => setSearch(e.target.value)}
          className="w-full pl-10 pr-4 py-2.5 bg-slate-900 border border-slate-800 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>

      {/* Table */}
      <div className="bg-slate-900 rounded-xl border border-slate-800 overflow-hidden">
        <table className="w-full">
          <thead>
            <tr className="border-b border-slate-800">
              <th className="text-left px-6 py-3 text-xs font-medium text-slate-400 uppercase">Entity</th>
              <th className="text-left px-6 py-3 text-xs font-medium text-slate-400 uppercase">Type</th>
              <th className="text-left px-6 py-3 text-xs font-medium text-slate-400 uppercase">Jurisdictions</th>
              <th className="text-left px-6 py-3 text-xs font-medium text-slate-400 uppercase">Compliance</th>
              <th className="text-left px-6 py-3 text-xs font-medium text-slate-400 uppercase">Risk</th>
              <th className="text-left px-6 py-3 text-xs font-medium text-slate-400 uppercase">Obligations</th>
            </tr>
          </thead>
          <tbody>
            {entities.map((entity) => (
              <tr key={entity.id} className="border-b border-slate-800/50 hover:bg-slate-800/30 transition-colors">
                <td className="px-6 py-4">
                  <Link href={`/entities/${entity.id}`} className="text-sm font-medium text-white hover:text-blue-400 transition-colors">
                    {entity.name}
                  </Link>
                </td>
                <td className="px-6 py-4">
                  <Badge variant="outline">{entity.entity_type.replace("_", " ")}</Badge>
                </td>
                <td className="px-6 py-4">
                  <div className="flex gap-1">{entity.jurisdictions.map(j => <JurisdictionBadge key={j} jurisdiction={j} />)}</div>
                </td>
                <td className="px-6 py-4">
                  {entity.compliance_rate != null ? (
                    <div className="flex items-center gap-2">
                      <div className="w-20 h-2 bg-slate-700 rounded-full overflow-hidden">
                        <div
                          className={cn("h-full rounded-full", entity.compliance_rate >= 70 ? "bg-emerald-400" : entity.compliance_rate >= 40 ? "bg-amber-400" : "bg-red-400")}
                          style={{ width: `${entity.compliance_rate}%` }}
                        />
                      </div>
                      <span className="text-sm text-slate-400">{entity.compliance_rate}%</span>
                    </div>
                  ) : <span className="text-sm text-slate-500">—</span>}
                </td>
                <td className="px-6 py-4">
                  {entity.risk_score != null ? (
                    <span className={cn("text-sm font-medium", getRiskColor(entity.risk_score))}>{Math.round(entity.risk_score)}</span>
                  ) : <span className="text-sm text-slate-500">—</span>}
                </td>
                <td className="px-6 py-4">
                  <span className="text-sm text-slate-400">{entity.total_obligations ?? 0}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {entities.length === 0 && (
          <div className="flex flex-col items-center justify-center py-16 text-slate-500">
            <Building2 className="h-12 w-12 mb-3 opacity-50" />
            <p>No entities found</p>
          </div>
        )}
      </div>

      {/* Create Modal */}
      {showCreate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 w-full max-w-md">
            <h2 className="text-lg font-semibold text-white mb-4">Add Entity</h2>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-400 mb-1">Name</label>
                <input value={newEntity.name} onChange={e => setNewEntity({...newEntity, name: e.target.value})}
                  className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white focus:ring-2 focus:ring-blue-500 focus:outline-none" />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-400 mb-1">Type</label>
                <select value={newEntity.entity_type} onChange={e => setNewEntity({...newEntity, entity_type: e.target.value})}
                  className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white focus:ring-2 focus:ring-blue-500 focus:outline-none">
                  {["corporation", "bank", "fintech", "fund", "mining_company", "insurer"].map(t => <option key={t} value={t}>{t.replace("_", " ")}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-400 mb-1">Jurisdictions</label>
                <div className="flex gap-2">
                  {["US", "UK", "EU"].map(j => (
                    <button key={j} onClick={() => setNewEntity({...newEntity, jurisdictions: toggleArrayItem(newEntity.jurisdictions, j)})}
                      className={cn("px-3 py-1.5 rounded-lg text-sm font-medium border transition-colors",
                        newEntity.jurisdictions.includes(j) ? "bg-blue-500/20 text-blue-400 border-blue-500/30" : "bg-slate-800 text-slate-400 border-slate-700 hover:border-slate-600")}>
                      {j}
                    </button>
                  ))}
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-400 mb-1">Sectors</label>
                <div className="flex flex-wrap gap-2">
                  {["financial_services", "fintech", "payments", "mining", "data_protection", "technology"].map(s => (
                    <button key={s} onClick={() => setNewEntity({...newEntity, sectors: toggleArrayItem(newEntity.sectors, s)})}
                      className={cn("px-2.5 py-1 rounded-lg text-xs font-medium border transition-colors",
                        newEntity.sectors.includes(s) ? "bg-blue-500/20 text-blue-400 border-blue-500/30" : "bg-slate-800 text-slate-400 border-slate-700 hover:border-slate-600")}>
                      {s.replace("_", " ")}
                    </button>
                  ))}
                </div>
              </div>
            </div>
            <div className="flex justify-end gap-3 mt-6">
              <button onClick={() => setShowCreate(false)} className="px-4 py-2 text-sm text-slate-400 hover:text-white transition-colors">Cancel</button>
              <button onClick={handleCreate} disabled={!newEntity.name}
                className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-sm font-medium rounded-lg transition-colors">
                Create Entity
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
