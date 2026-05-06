import { Database, Hospital, Sparkles } from "lucide-react";

interface NarrativeBannerProps {
  totalRows?: number;
  numClients?: number;
  positiveRate?: number;
}

export function NarrativeBanner({
  totalRows,
  numClients,
  positiveRate,
}: NarrativeBannerProps) {
  return (
    <section className="relative overflow-hidden rounded-2xl border border-teal-200/60 bg-gradient-to-br from-teal-50 via-emerald-50/40 to-background p-6 shadow-sm">
      <div
        aria-hidden
        className="pointer-events-none absolute -right-12 -top-12 h-40 w-40 rounded-full bg-teal-300/20 blur-2xl"
      />
      <div
        aria-hidden
        className="pointer-events-none absolute -bottom-16 -left-12 h-44 w-44 rounded-full bg-emerald-300/15 blur-3xl"
      />
      <div className="relative space-y-4">
        <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-teal-800">
          <Sparkles className="h-3 w-3" />
          Phase 3.6 · FL Demo
        </div>
        <h1 className="font-heading text-2xl font-semibold tracking-tight text-foreground sm:text-3xl">
          Federated Learning on the Pima Indians Diabetes dataset
        </h1>
        <p className="max-w-2xl text-sm leading-relaxed text-foreground/80 sm:text-[15px]">
          Three simulated hospitals partition the dataset by patient age and
          train a shared model — without ever exchanging raw records. Compare
          <strong> FedAvg</strong> and <strong>FedProx</strong> against a
          centralised upper bound and watch the global model converge
          round-by-round.
        </p>
        <div className="flex flex-wrap items-center gap-2 pt-2">
          <Stat
            icon={<Database className="h-3 w-3" />}
            label="Rows"
            value={totalRows?.toLocaleString() ?? "—"}
          />
          <Stat
            icon={<Hospital className="h-3 w-3" />}
            label="Simulated hospitals"
            value={numClients?.toString() ?? "—"}
          />
          <Stat
            icon={<Sparkles className="h-3 w-3" />}
            label="Diabetic prevalence"
            value={
              positiveRate !== undefined
                ? `${(positiveRate * 100).toFixed(1)}%`
                : "—"
            }
          />
        </div>
      </div>
    </section>
  );
}

function Stat({
  icon,
  label,
  value,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
}) {
  return (
    <span className="inline-flex items-center gap-2 rounded-full border border-border/60 bg-card/80 px-3 py-1 text-xs backdrop-blur">
      <span className="text-teal-700">{icon}</span>
      <span className="text-muted-foreground">{label}</span>
      <span className="font-semibold tabular-nums text-foreground">
        {value}
      </span>
    </span>
  );
}
