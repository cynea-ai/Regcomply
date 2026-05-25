import { cn } from "@/lib/utils";

interface BadgeProps {
  children: React.ReactNode;
  variant?: "default" | "success" | "warning" | "danger" | "info" | "outline";
  className?: string;
}

const variants: Record<string, string> = {
  default: "bg-slate-700/50 text-slate-300 border-slate-600",
  success: "bg-emerald-400/10 text-emerald-400 border-emerald-400/20",
  warning: "bg-amber-400/10 text-amber-400 border-amber-400/20",
  danger: "bg-red-400/10 text-red-400 border-red-400/20",
  info: "bg-blue-400/10 text-blue-400 border-blue-400/20",
  outline: "bg-transparent text-slate-400 border-slate-600",
};

export function Badge({ children, variant = "default", className }: BadgeProps) {
  return (
    <span className={cn(
      "inline-flex items-center px-2 py-0.5 text-xs font-medium rounded-md border",
      variants[variant], className
    )}>
      {children}
    </span>
  );
}

export function JurisdictionBadge({ jurisdiction }: { jurisdiction: string }) {
  const colors: Record<string, string> = {
    US: "bg-blue-400/10 text-blue-400 border-blue-400/20",
    UK: "bg-indigo-400/10 text-indigo-400 border-indigo-400/20",
    EU: "bg-violet-400/10 text-violet-400 border-violet-400/20",
  };
  return (
    <span className={cn(
      "inline-flex items-center px-2 py-0.5 text-xs font-semibold rounded-md border",
      colors[jurisdiction] || colors.US
    )}>
      {jurisdiction}
    </span>
  );
}

export function SeverityBadge({ severity }: { severity: string }) {
  const colors: Record<string, string> = {
    critical: "bg-red-400/10 text-red-400 border-red-400/20",
    high: "bg-orange-400/10 text-orange-400 border-orange-400/20",
    medium: "bg-amber-400/10 text-amber-400 border-amber-400/20",
    low: "bg-emerald-400/10 text-emerald-400 border-emerald-400/20",
  };
  return (
    <span className={cn(
      "inline-flex items-center px-2 py-0.5 text-xs font-medium rounded-md border capitalize",
      colors[severity] || colors.medium
    )}>
      {severity}
    </span>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    compliant: "bg-emerald-400/10 text-emerald-400 border-emerald-400/20",
    non_compliant: "bg-red-400/10 text-red-400 border-red-400/20",
    partially_compliant: "bg-amber-400/10 text-amber-400 border-amber-400/20",
    in_progress: "bg-blue-400/10 text-blue-400 border-blue-400/20",
    not_assessed: "bg-slate-400/10 text-slate-400 border-slate-400/20",
    active: "bg-emerald-400/10 text-emerald-400 border-emerald-400/20",
    proposed: "bg-amber-400/10 text-amber-400 border-amber-400/20",
    superseded: "bg-slate-400/10 text-slate-400 border-slate-400/20",
  };
  const label = status.split("_").map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(" ");
  return (
    <span className={cn(
      "inline-flex items-center px-2 py-0.5 text-xs font-medium rounded-md border",
      colors[status] || colors.not_assessed
    )}>
      {label}
    </span>
  );
}
