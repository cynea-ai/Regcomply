"use client";
import { useEffect, useState, useCallback } from "react";
import { Bell, CheckCheck, Loader2 } from "lucide-react";
import { api } from "@/lib/api";
import type { Alert } from "@/types";
import { formatRelativeDate, getSeverityColor } from "@/lib/utils";

export default function AlertsPage() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(true);

  const loadAlerts = useCallback(async () => {
    try {
      const data = await api.getAlerts();
      setAlerts(data);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadAlerts(); }, [loadAlerts]);

  const handleMarkRead = async (id: string) => {
    await api.markAlertRead(id);
    setAlerts((prev) => prev.map((a) => a.id === id ? { ...a, is_read: true } : a));
  };

  const handleMarkAllRead = async () => {
    await api.markAllAlertsRead();
    setAlerts((prev) => prev.map((a) => ({ ...a, is_read: true })));
  };

  const unreadCount = alerts.filter((a) => !a.is_read).length;

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <Loader2 className="h-6 w-6 text-blue-500 animate-spin" />
      </div>
    );
  }

  return (
    <div className="max-w-3xl">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-white">Alerts</h1>
          <p className="text-slate-400 text-sm">{unreadCount} unread</p>
        </div>
        {unreadCount > 0 && (
          <button
            onClick={handleMarkAllRead}
            className="flex items-center gap-2 px-4 py-2 text-sm text-slate-400 hover:text-white border border-slate-700 rounded-lg hover:bg-slate-800 transition-colors"
          >
            <CheckCheck className="h-4 w-4" />
            Mark all read
          </button>
        )}
      </div>

      {alerts.length === 0 ? (
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-12 text-center">
          <Bell className="h-12 w-12 text-slate-600 mx-auto mb-4" />
          <h2 className="text-lg font-semibold text-white mb-2">No alerts yet</h2>
          <p className="text-slate-400 max-w-sm mx-auto">
            You&apos;ll receive alerts when regulatory deadlines are approaching or when
            regulations change.
          </p>
        </div>
      ) : (
        <div className="space-y-2">
          {alerts.map((alert) => (
            <button
              key={alert.id}
              onClick={() => !alert.is_read && handleMarkRead(alert.id)}
              className={`w-full text-left bg-slate-900 rounded-lg border p-4 transition-colors hover:bg-slate-800/50 ${
                alert.is_read ? "border-slate-800" : "border-blue-500/30 bg-blue-500/5"
              }`}
            >
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium border ${getSeverityColor(alert.severity)}`}>
                      {alert.severity}
                    </span>
                    <span className="text-xs text-slate-500">
                      {formatRelativeDate(alert.created_at)}
                    </span>
                  </div>
                  <h3 className="text-sm font-medium text-white">{alert.title}</h3>
                  <p className="text-sm text-slate-400 mt-1">{alert.body}</p>
                </div>
                {!alert.is_read && (
                  <div className="h-2 w-2 bg-blue-500 rounded-full mt-2 shrink-0" />
                )}
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
