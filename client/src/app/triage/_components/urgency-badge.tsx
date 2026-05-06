import { AlertTriangle, Calendar, Siren, type LucideIcon } from "lucide-react";

import type { Urgency } from "@/lib/types";

const STYLES: Record<
  Urgency,
  {
    label: string;
    pill: string;
    glow: string;
    icon: LucideIcon;
  }
> = {
  EMERGENCY: {
    label: "Emergency",
    pill: "bg-gradient-to-br from-rose-500 to-red-600 text-white ring-1 ring-inset ring-white/15",
    glow: "shadow-md shadow-red-500/25",
    icon: Siren,
  },
  URGENT: {
    label: "Urgent",
    pill: "bg-gradient-to-br from-amber-400 to-amber-600 text-white ring-1 ring-inset ring-white/15",
    glow: "shadow-md shadow-amber-500/25",
    icon: AlertTriangle,
  },
  ROUTINE: {
    label: "Routine",
    pill: "bg-gradient-to-br from-emerald-500 to-emerald-700 text-white ring-1 ring-inset ring-white/15",
    glow: "shadow-md shadow-emerald-600/20",
    icon: Calendar,
  },
};

export function UrgencyBadge({ urgency }: { urgency: Urgency }) {
  const style = STYLES[urgency];
  const Icon = style.icon;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-[11px] font-semibold uppercase tracking-[0.08em] ${style.pill} ${style.glow}`}
    >
      <Icon className="h-3 w-3" strokeWidth={2.5} />
      {style.label}
    </span>
  );
}
