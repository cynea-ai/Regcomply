"use client";
import { useEffect, useState, useCallback } from "react";
import { useAuthStore } from "@/lib/store";
import { api } from "@/lib/api";
import type { Jurisdiction, Industry, OnboardingStatus, OrgMember, UserRole } from "@/types";
import {
  Building2, Globe, Factory, Users, Save, Loader2, Check, Plus,
  Trash2, X, Shield,
} from "lucide-react";

type Tab = "general" | "jurisdictions" | "members";

export default function SettingsPage() {
  const { user } = useAuthStore();
  const [tab, setTab] = useState<Tab>("general");

  // Redirect non-admins
  if (user?.role !== "admin") {
    return (
      <div className="max-w-2xl">
        <h1 className="text-2xl font-bold text-white mb-4">Settings</h1>
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-8 text-center">
          <Shield className="h-12 w-12 text-slate-500 mx-auto mb-4" />
          <p className="text-slate-400">You need admin access to view organization settings.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-4xl">
      <h1 className="text-2xl font-bold text-white mb-1">Organization Settings</h1>
      <p className="text-slate-400 mb-6">Manage your organization, jurisdictions, and team</p>

      {/* Tabs */}
      <div className="flex gap-1 mb-6 bg-slate-900 border border-slate-800 rounded-lg p-1 w-fit">
        {[
          { key: "general" as Tab, label: "General", icon: Building2 },
          { key: "jurisdictions" as Tab, label: "Jurisdictions & Industries", icon: Globe },
          { key: "members" as Tab, label: "Team Members", icon: Users },
        ].map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            className={`flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-md transition-colors ${
              tab === t.key
                ? "bg-slate-800 text-white"
                : "text-slate-400 hover:text-white"
            }`}
          >
            <t.icon className="h-4 w-4" />
            <span className="hidden sm:inline">{t.label}</span>
          </button>
        ))}
      </div>

      {tab === "general" && <GeneralSettings />}
      {tab === "jurisdictions" && <JurisdictionSettings />}
      {tab === "members" && <MemberSettings />}
    </div>
  );
}

function GeneralSettings() {
  const { user, setUser } = useAuthStore();
  const [orgName, setOrgName] = useState("");
  const [orgSlug, setOrgSlug] = useState("");
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState("");
  const [loadingStatus, setLoadingStatus] = useState(true);

  useEffect(() => {
    api.getOnboardingStatus()
      .then((status) => {
        setOrgName(status.org_name);
        setOrgSlug(status.org_slug);
      })
      .catch(() => setError("Failed to load settings"))
      .finally(() => setLoadingStatus(false));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    setSaved(false);

    try {
      const updated = await api.updateOrg({ name: orgName, slug: orgSlug });
      setSaved(true);
      // Update user store with new org name
      if (user) {
        setUser({ ...user, org_name: updated.org_name });
      }
      setTimeout(() => setSaved(false), 3000);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to save");
    } finally {
      setSaving(false);
    }
  };

  if (loadingStatus) {
    return <SettingsSkeleton />;
  }

  return (
    <div className="bg-slate-900 rounded-xl border border-slate-800 p-6">
      <h2 className="text-lg font-semibold text-white mb-4">Organization Details</h2>

      <form onSubmit={handleSave} className="space-y-4">
        <div>
          <label htmlFor="settings-org-name" className="block text-sm font-medium text-slate-400 mb-1.5">
            Organization name
          </label>
          <input
            id="settings-org-name"
            type="text"
            value={orgName}
            onChange={(e) => setOrgName(e.target.value)}
            className="w-full px-4 py-2.5 bg-slate-800 border border-slate-700 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          />
        </div>

        <div>
          <label htmlFor="settings-slug" className="block text-sm font-medium text-slate-400 mb-1.5">
            URL slug
          </label>
          <input
            id="settings-slug"
            type="text"
            value={orgSlug}
            onChange={(e) => setOrgSlug(e.target.value)}
            className="w-full px-4 py-2.5 bg-slate-800 border border-slate-700 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-400 mb-1.5">Plan</label>
          <div className="px-4 py-2.5 bg-slate-800/50 border border-slate-700 rounded-lg text-slate-400">
            Trial
          </div>
        </div>

        {error && (
          <div role="alert" className="text-sm text-red-400 bg-red-400/10 border border-red-400/20 rounded-lg px-4 py-2">
            {error}
          </div>
        )}

        <button
          type="submit"
          disabled={saving}
          className="flex items-center gap-2 px-6 py-2.5 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-sm font-medium rounded-lg transition-colors"
        >
          {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : saved ? <Check className="h-4 w-4" /> : <Save className="h-4 w-4" />}
          {saved ? "Saved" : "Save changes"}
        </button>
      </form>
    </div>
  );
}

function JurisdictionSettings() {
  const [allJurisdictions, setAllJurisdictions] = useState<Jurisdiction[]>([]);
  const [allIndustries, setAllIndustries] = useState<Industry[]>([]);
  const [selectedJurisdictions, setSelectedJurisdictions] = useState<Set<string>>(new Set());
  const [selectedIndustries, setSelectedIndustries] = useState<Set<string>>(new Set());
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [loading, setLoading] = useState(true);

  const loadData = useCallback(async () => {
    try {
      const [jurisdictions, industries, status] = await Promise.all([
        api.getJurisdictions(),
        api.getIndustries(),
        api.getOnboardingStatus(),
      ]);
      setAllJurisdictions(jurisdictions);
      setAllIndustries(industries);
      setSelectedJurisdictions(new Set(status.selected_jurisdictions.map((j) => j.id)));
      setSelectedIndustries(new Set(status.selected_industries.map((i) => i.id)));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadData(); }, [loadData]);

  const handleSave = async () => {
    setSaving(true);
    setSaved(false);
    try {
      await api.updateOrgJurisdictions(Array.from(selectedJurisdictions));
      await api.updateOrgIndustries(Array.from(selectedIndustries));
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <SettingsSkeleton />;

  return (
    <div className="space-y-6">
      <div className="bg-slate-900 rounded-xl border border-slate-800 p-6">
        <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
          <Globe className="h-5 w-5 text-blue-400" />
          Jurisdictions
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          {allJurisdictions.map((j) => {
            const selected = selectedJurisdictions.has(j.id);
            return (
              <button
                key={j.id}
                onClick={() => {
                  setSelectedJurisdictions((prev) => {
                    const next = new Set(prev);
                    if (next.has(j.id)) next.delete(j.id);
                    else next.add(j.id);
                    return next;
                  });
                }}
                className={`p-4 rounded-lg border-2 text-left transition-all ${
                  selected
                    ? "border-blue-500 bg-blue-500/10"
                    : "border-slate-700 bg-slate-800 hover:border-slate-600"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-bold text-white">{j.code}</span>
                  {selected && (
                    <div className="h-5 w-5 bg-blue-500 rounded-full flex items-center justify-center">
                      <Check className="h-3 w-3 text-white" />
                    </div>
                  )}
                </div>
                <p className="text-sm text-slate-400 mt-1">{j.name}</p>
              </button>
            );
          })}
        </div>
      </div>

      <div className="bg-slate-900 rounded-xl border border-slate-800 p-6">
        <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
          <Factory className="h-5 w-5 text-blue-400" />
          Industries
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {allIndustries.map((i) => {
            const selected = selectedIndustries.has(i.id);
            return (
              <button
                key={i.id}
                onClick={() => {
                  setSelectedIndustries((prev) => {
                    const next = new Set(prev);
                    if (next.has(i.id)) next.delete(i.id);
                    else next.add(i.id);
                    return next;
                  });
                }}
                className={`p-3 rounded-lg border-2 text-left transition-all ${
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
      </div>

      <button
        onClick={handleSave}
        disabled={saving}
        className="flex items-center gap-2 px-6 py-2.5 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-sm font-medium rounded-lg transition-colors"
      >
        {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : saved ? <Check className="h-4 w-4" /> : <Save className="h-4 w-4" />}
        {saved ? "Saved" : "Save changes"}
      </button>
    </div>
  );
}

function MemberSettings() {
  const { user } = useAuthStore();
  const [members, setMembers] = useState<OrgMember[]>([]);
  const [loading, setLoading] = useState(true);
  const [showInvite, setShowInvite] = useState(false);
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteName, setInviteName] = useState("");
  const [inviteRole, setInviteRole] = useState<UserRole>("analyst");
  const [inviting, setInviting] = useState(false);
  const [error, setError] = useState("");

  const loadMembers = useCallback(async () => {
    try {
      const data = await api.getMembers();
      setMembers(data);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadMembers(); }, [loadMembers]);

  const handleInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    setInviting(true);
    setError("");

    try {
      await api.inviteMember({ email: inviteEmail, name: inviteName, role: inviteRole });
      setShowInvite(false);
      setInviteEmail("");
      setInviteName("");
      setInviteRole("analyst");
      await loadMembers();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to invite member");
    } finally {
      setInviting(false);
    }
  };

  const handleRoleChange = async (memberId: string, role: string) => {
    try {
      await api.updateMemberRole(memberId, role);
      await loadMembers();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to update role");
    }
  };

  const handleRemove = async (memberId: string) => {
    if (!confirm("Are you sure you want to remove this member?")) return;
    try {
      await api.removeMember(memberId);
      await loadMembers();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to remove member");
    }
  };

  if (loading) return <SettingsSkeleton />;

  return (
    <div className="bg-slate-900 rounded-xl border border-slate-800">
      <div className="flex items-center justify-between p-6 border-b border-slate-800">
        <div>
          <h2 className="text-lg font-semibold text-white">Team Members</h2>
          <p className="text-sm text-slate-400">{members.length} member{members.length !== 1 ? "s" : ""}</p>
        </div>
        <button
          onClick={() => setShowInvite(!showInvite)}
          className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium rounded-lg transition-colors"
        >
          {showInvite ? <X className="h-4 w-4" /> : <Plus className="h-4 w-4" />}
          {showInvite ? "Cancel" : "Add member"}
        </button>
      </div>

      {/* Invite form */}
      {showInvite && (
        <form onSubmit={handleInvite} className="p-6 border-b border-slate-800 bg-slate-800/30">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <input
              type="text"
              placeholder="Full name"
              value={inviteName}
              onChange={(e) => setInviteName(e.target.value)}
              required
              className="px-4 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
            />
            <input
              type="email"
              placeholder="Email"
              value={inviteEmail}
              onChange={(e) => setInviteEmail(e.target.value)}
              required
              className="px-4 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
            />
            <div className="flex gap-2">
              <select
                value={inviteRole}
                onChange={(e) => setInviteRole(e.target.value as UserRole)}
                className="flex-1 px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="admin">Admin</option>
                <option value="analyst">Analyst</option>
                <option value="viewer">Viewer</option>
              </select>
              <button
                type="submit"
                disabled={inviting}
                className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-sm font-medium rounded-lg transition-colors"
              >
                {inviting ? <Loader2 className="h-4 w-4 animate-spin" /> : "Add"}
              </button>
            </div>
          </div>
        </form>
      )}

      {error && (
        <div role="alert" className="mx-6 mt-4 text-sm text-red-400 bg-red-400/10 border border-red-400/20 rounded-lg px-4 py-2">
          {error}
        </div>
      )}

      {/* Member list */}
      <div className="divide-y divide-slate-800">
        {members.map((member) => (
          <div key={member.id} className="flex items-center justify-between p-4 px-6">
            <div className="flex items-center gap-3">
              <div className="h-9 w-9 rounded-full bg-blue-500/20 flex items-center justify-center text-blue-400 text-sm font-medium">
                {member.name.charAt(0)}
              </div>
              <div>
                <p className="text-sm font-medium text-white">
                  {member.name}
                  {member.id === user?.id && (
                    <span className="ml-2 text-xs text-slate-500">(you)</span>
                  )}
                </p>
                <p className="text-xs text-slate-500">{member.email}</p>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <select
                value={member.role}
                onChange={(e) => handleRoleChange(member.id, e.target.value)}
                disabled={member.id === user?.id}
                className="px-3 py-1.5 bg-slate-800 border border-slate-700 rounded-md text-sm text-white disabled:opacity-50 disabled:cursor-not-allowed focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="admin">Admin</option>
                <option value="analyst">Analyst</option>
                <option value="viewer">Viewer</option>
              </select>

              {member.id !== user?.id && (
                <button
                  onClick={() => handleRemove(member.id)}
                  className="p-1.5 text-slate-400 hover:text-red-400 transition-colors rounded"
                  aria-label={`Remove ${member.name}`}
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              )}
            </div>
          </div>
        ))}

        {members.length === 0 && (
          <div className="p-8 text-center text-slate-500">
            <Users className="h-8 w-8 mx-auto mb-2 opacity-50" />
            <p>No team members yet. Add your first member above.</p>
          </div>
        )}
      </div>
    </div>
  );
}

function SettingsSkeleton() {
  return (
    <div className="bg-slate-900 rounded-xl border border-slate-800 p-6 space-y-4">
      {[1, 2, 3].map((i) => (
        <div key={i} className="space-y-2">
          <div className="h-4 w-24 bg-slate-800 rounded animate-pulse" />
          <div className="h-10 w-full bg-slate-800 rounded animate-pulse" />
        </div>
      ))}
    </div>
  );
}
