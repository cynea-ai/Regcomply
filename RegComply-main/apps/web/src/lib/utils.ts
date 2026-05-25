import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDate(date: string | undefined): string {
  if (!date) return "N/A";
  return new Date(date).toLocaleDateString("en-US", {
    year: "numeric", month: "short", day: "numeric",
  });
}

export function formatRelativeDate(date: string): string {
  const now = new Date();
  const d = new Date(date);
  const diff = now.getTime() - d.getTime();
  const days = Math.floor(diff / (1000 * 60 * 60 * 24));
  if (days === 0) return "Today";
  if (days === 1) return "Yesterday";
  if (days < 7) return `${days} days ago`;
  if (days < 30) {
    const weeks = Math.floor(days / 7);
    return `${weeks} ${weeks === 1 ? "week" : "weeks"} ago`;
  }
  return formatDate(date);
}

export function getSeverityColor(severity: string): string {
  const colors: Record<string, string> = {
    critical: "text-red-400 bg-red-400/10 border-red-400/20",
    high: "text-orange-400 bg-orange-400/10 border-orange-400/20",
    medium: "text-amber-400 bg-amber-400/10 border-amber-400/20",
    low: "text-emerald-400 bg-emerald-400/10 border-emerald-400/20",
  };
  return colors[severity] || colors.medium;
}

export function getStatusColor(status: string): string {
  const colors: Record<string, string> = {
    compliant: "text-emerald-400 bg-emerald-400/10 border-emerald-400/20",
    non_compliant: "text-red-400 bg-red-400/10 border-red-400/20",
    partially_compliant: "text-amber-400 bg-amber-400/10 border-amber-400/20",
    in_progress: "text-blue-400 bg-blue-400/10 border-blue-400/20",
    not_assessed: "text-slate-400 bg-slate-400/10 border-slate-400/20",
    not_applicable: "text-slate-500 bg-slate-500/10 border-slate-500/20",
  };
  return colors[status] || colors.not_assessed;
}

export function getStatusLabel(status: string): string {
  return status.split("_").map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(" ");
}

export function getJurisdictionFlag(jurisdiction: string): string {
  const flags: Record<string, string> = { US: "US", UK: "UK", EU: "EU" };
  return flags[jurisdiction] || jurisdiction;
}

export function getRiskColor(score: number): string {
  if (score >= 80) return "text-red-400";
  if (score >= 60) return "text-orange-400";
  if (score >= 30) return "text-amber-400";
  return "text-emerald-400";
}
