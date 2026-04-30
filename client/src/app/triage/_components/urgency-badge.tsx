import { AlertTriangle, Calendar, Siren } from "lucide-react";

import type { Urgency } from "@/lib/types";

const STYLES: Record<
  Urgency,
  { label: string; className: string; icon: React.ComponentType<{ className?: string }> }
> = {
  EMERGENCY: {
    label: "Emergency",
    className: "bg-red-100 text-red-900 border-red-200",
    icon: Siren,
  },
  URGENT: {
    label: "Urgent",
    className: "bg-amber-100 text-amber-900 border-amber-200",
    icon: AlertTriangle,
  },
  ROUTINE: {
    label: "Routine",
    className: "bg-emerald-100 text-emerald-900 border-emerald-200",
    icon: Calendar,
  },
};

export function UrgencyBadge({ urgency }: { urgency: Urgency }) {
  const style = STYLES[urgency];
  const Icon = style.icon;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wide ${style.className}`}
    >
      <Icon className="h-3 w-3" />
      {style.label}
    </span>
  );
}
