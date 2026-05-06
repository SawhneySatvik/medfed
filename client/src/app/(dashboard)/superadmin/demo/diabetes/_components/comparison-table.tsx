"use client";

import { Database, Target } from "lucide-react";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type { DemoBaseline, DemoRun } from "@/lib/types";

interface ComparisonTableProps {
  baseline: DemoBaseline | undefined;
  runs: DemoRun[];
}

interface Row {
  label: string;
  description: string;
  accuracy: number;
  f1: number;
  precision: number;
  recall: number;
  loss: number;
  n: number;
  highlight: "centralised" | "fedavg" | "fedprox";
  badge: string;
}

const HIGHLIGHT: Record<Row["highlight"], string> = {
  centralised:
    "border-emerald-200 bg-emerald-50/60 ring-emerald-200/40",
  fedavg: "border-teal-200 bg-teal-50/60 ring-teal-200/40",
  fedprox: "border-violet-200 bg-violet-50/60 ring-violet-200/40",
};

const BADGE_COLOR: Record<Row["highlight"], string> = {
  centralised: "bg-emerald-600",
  fedavg: "bg-teal-600",
  fedprox: "bg-violet-600",
};

export function ComparisonTable({ baseline, runs }: ComparisonTableProps) {
  // Most-recent completed run for each strategy.
  const completed = runs.filter(
    (r) => r.status === "completed" && r.final_metrics,
  );
  const latestFedAvg = completed.find((r) => r.strategy === "fedavg") ?? null;
  const latestFedProx = completed.find((r) => r.strategy === "fedprox") ?? null;

  const rows: Row[] = [];
  if (baseline) {
    rows.push({
      label: "Centralised",
      description: "All data pooled · upper-bound reference",
      accuracy: baseline.accuracy,
      f1: baseline.f1,
      precision: baseline.precision,
      recall: baseline.recall,
      loss: baseline.loss,
      n: baseline.test_size,
      highlight: "centralised",
      badge: "Baseline",
    });
  }
  if (latestFedAvg) {
    const m = latestFedAvg.final_metrics!;
    rows.push({
      label: `FedAvg · run #${latestFedAvg.id}`,
      description: `${latestFedAvg.num_rounds} rounds × ${latestFedAvg.local_epochs} local epochs`,
      accuracy: m.accuracy,
      f1: m.f1,
      precision: m.precision,
      recall: m.recall,
      loss: m.loss,
      n: m.n_test,
      highlight: "fedavg",
      badge: "Federated",
    });
  }
  if (latestFedProx) {
    const m = latestFedProx.final_metrics!;
    rows.push({
      label: `FedProx · run #${latestFedProx.id}`,
      description: `${latestFedProx.num_rounds} rounds · μ=${latestFedProx.fedprox_mu ?? "—"}`,
      accuracy: m.accuracy,
      f1: m.f1,
      precision: m.precision,
      recall: m.recall,
      loss: m.loss,
      n: m.n_test,
      highlight: "fedprox",
      badge: "Federated · proximal",
    });
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 font-heading text-base">
          <Target className="h-4 w-4 text-teal-700" />
          Approach comparison
        </CardTitle>
        <CardDescription>
          Latest run per strategy on the same held-out test set. The
          centralised baseline is the upper bound an FL approach is trying
          to match without data sharing.
        </CardDescription>
      </CardHeader>
      <CardContent>
        {rows.length === 0 ? (
          <div className="rounded-xl border border-dashed border-border/60 bg-muted/20 p-6 text-center text-sm text-muted-foreground">
            <Database className="mx-auto mb-2 h-5 w-5 text-muted-foreground/60" />
            Run FedAvg or FedProx to populate this comparison.
          </div>
        ) : (
          <div className="space-y-2">
            {rows.map((r, i) => (
              <ComparisonRow
                key={r.label}
                row={r}
                isBest={
                  i ===
                  rows
                    .map((row, idx) => ({ idx, acc: row.accuracy }))
                    .reduce((a, b) => (b.acc > a.acc ? b : a), {
                      idx: 0,
                      acc: -1,
                    }).idx
                }
              />
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function ComparisonRow({ row, isBest }: { row: Row; isBest: boolean }) {
  return (
    <div
      className={`flex flex-wrap items-center gap-3 rounded-xl border ${HIGHLIGHT[row.highlight]} p-3 ring-1`}
    >
      <div className="min-w-[180px] flex-1">
        <div className="flex items-center gap-2">
          <span
            className={`h-2 w-2 rounded-full ${BADGE_COLOR[row.highlight]}`}
          />
          <p className="text-[13px] font-semibold">{row.label}</p>
          {isBest && (
            <span className="rounded-full bg-emerald-600 px-1.5 py-0.5 text-[9px] font-bold uppercase tracking-wider text-white">
              Top
            </span>
          )}
        </div>
        <p className="mt-0.5 text-[11px] text-muted-foreground">
          {row.description}
        </p>
      </div>
      <Stat label="Acc" value={`${(row.accuracy * 100).toFixed(1)}%`} primary />
      <Stat label="F1" value={row.f1.toFixed(3)} />
      <Stat label="Prec" value={`${(row.precision * 100).toFixed(0)}%`} />
      <Stat label="Recall" value={`${(row.recall * 100).toFixed(0)}%`} />
      <Stat label="Loss" value={row.loss.toFixed(3)} />
      <Stat label="N" value={row.n.toString()} />
    </div>
  );
}

function Stat({
  label,
  value,
  primary,
}: {
  label: string;
  value: string;
  primary?: boolean;
}) {
  return (
    <div className="flex flex-col items-center px-2 leading-tight">
      <span className="text-[9px] font-semibold uppercase tracking-wider text-muted-foreground">
        {label}
      </span>
      <span
        className={`tabular-nums ${
          primary
            ? "font-heading text-base font-bold text-foreground"
            : "text-[12px] font-semibold text-foreground/80"
        }`}
      >
        {value}
      </span>
    </div>
  );
}
