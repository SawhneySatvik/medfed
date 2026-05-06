"use client";

import { useEffect, useState } from "react";
import { ArrowLeft, History } from "lucide-react";
import Link from "next/link";

import { Button } from "@/components/ui/button";
import {
  isDemoRunActive,
  useDemoBaseline,
  useDemoDataset,
  useDemoRun,
  useDemoRunHistory,
  useDemoRunRounds,
} from "@/lib/hooks/use-demo-fl";

import { ComparisonTable } from "./_components/comparison-table";
import { ConfusionMatrix } from "./_components/confusion-matrix";
import { ConvergenceChart } from "./_components/convergence-chart";
import { DatasetSummary } from "./_components/dataset-summary";
import { NarrativeBanner } from "./_components/narrative-banner";
import { StrategyControls } from "./_components/strategy-controls";

export default function DiabetesDemoPage() {
  const datasetQ = useDemoDataset();
  const baselineQ = useDemoBaseline();
  const historyQ = useDemoRunHistory();

  const [activeRunId, setActiveRunId] = useState<number | null>(null);

  // Auto-select the most recent run on mount so users see the last
  // session's results without clicking "rerun" first.
  useEffect(() => {
    if (activeRunId !== null) return;
    const items = historyQ.data?.items ?? [];
    if (items.length > 0) setActiveRunId(items[0].id);
  }, [historyQ.data, activeRunId]);

  const runQ = useDemoRun(activeRunId);
  const isActive = isDemoRunActive(runQ.data?.status);
  const roundsQ = useDemoRunRounds(activeRunId, isActive);

  const completedRuns = (historyQ.data?.items ?? []).filter(
    (r) => r.status === "completed",
  );

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <Button variant="ghost" size="sm" asChild className="-ml-2 h-8">
          <Link href="/superadmin/demo">
            <ArrowLeft className="mr-1 h-3.5 w-3.5" />
            All demos
          </Link>
        </Button>
      </div>

      <NarrativeBanner
        totalRows={datasetQ.data?.total_rows}
        numClients={datasetQ.data?.num_clients}
        positiveRate={datasetQ.data?.positive_rate}
      />

      <div className="grid gap-4 lg:grid-cols-2">
        <DatasetSummary
          dataset={datasetQ.data}
          isLoading={datasetQ.isLoading}
        />
        <StrategyControls
          activeRun={runQ.data ?? null}
          onRunStarted={(id) => setActiveRunId(id)}
        />
      </div>

      <ConvergenceChart
        run={runQ.data ?? null}
        rounds={roundsQ.data}
        baseline={baselineQ.data}
        partitions={datasetQ.data?.partitions}
        metric="accuracy"
      />

      <div className="grid gap-4 lg:grid-cols-2">
        <ConvergenceChart
          run={runQ.data ?? null}
          rounds={roundsQ.data}
          baseline={baselineQ.data}
          partitions={datasetQ.data?.partitions}
          metric="loss"
        />
        {runQ.data?.status === "completed" && runQ.data.final_metrics ? (
          <ConfusionMatrix
            matrix={runQ.data.final_metrics.confusion}
            title={`Confusion matrix · ${runQ.data.strategy.toUpperCase()}`}
            caption={`Run #${runQ.data.id} · ${runQ.data.final_metrics.n_test} held-out test patients`}
          />
        ) : (
          <PlaceholderPanel />
        )}
      </div>

      <ComparisonTable
        baseline={baselineQ.data}
        runs={historyQ.data?.items ?? []}
      />

      {completedRuns.length > 0 && (
        <RunHistoryStrip
          runs={completedRuns.slice(0, 5)}
          activeRunId={activeRunId}
          onSelect={setActiveRunId}
        />
      )}
    </div>
  );
}

function PlaceholderPanel() {
  return (
    <div className="flex h-full min-h-[260px] flex-col items-center justify-center gap-2 rounded-2xl border border-dashed border-border/60 bg-muted/20 p-6 text-center">
      <p className="text-sm font-medium text-foreground/80">
        Confusion matrix & final metrics
      </p>
      <p className="max-w-xs text-xs text-muted-foreground">
        Populates automatically once the active run finishes — TP / FP / FN /
        TN against the same held-out test set the centralised baseline used.
      </p>
    </div>
  );
}

function RunHistoryStrip({
  runs,
  activeRunId,
  onSelect,
}: {
  runs: Array<{ id: number; strategy: string; final_metrics: { accuracy: number } | null; created_at: string }>;
  activeRunId: number | null;
  onSelect: (id: number) => void;
}) {
  return (
    <section className="space-y-2">
      <h2 className="flex items-center gap-1.5 font-heading text-sm font-semibold tracking-tight">
        <History className="h-3.5 w-3.5 text-muted-foreground" />
        Recent runs
      </h2>
      <div className="flex flex-wrap gap-2">
        {runs.map((r) => {
          const active = r.id === activeRunId;
          const acc = r.final_metrics?.accuracy ?? 0;
          return (
            <button
              key={r.id}
              type="button"
              onClick={() => onSelect(r.id)}
              className={`flex min-w-[140px] flex-col items-start gap-0.5 rounded-xl border px-3 py-2 text-left text-xs transition-all hover:-translate-y-px hover:shadow-sm ${
                active
                  ? "border-teal-300 bg-teal-50/60 shadow-sm"
                  : "border-border/60 bg-card"
              }`}
            >
              <span className="flex items-center gap-1.5">
                <span
                  className={`h-2 w-2 rounded-full ${
                    r.strategy === "fedavg" ? "bg-teal-600" : "bg-violet-600"
                  }`}
                />
                <span className="text-[11px] font-semibold uppercase tracking-wider">
                  {r.strategy}
                </span>
                <span className="text-[10px] text-muted-foreground">
                  #{r.id}
                </span>
              </span>
              <span className="font-heading text-base font-bold tabular-nums">
                {(acc * 100).toFixed(1)}%
              </span>
              <span className="text-[10px] text-muted-foreground">
                {new Date(r.created_at).toLocaleTimeString([], {
                  hour: "numeric",
                  minute: "2-digit",
                })}
              </span>
            </button>
          );
        })}
      </div>
    </section>
  );
}
