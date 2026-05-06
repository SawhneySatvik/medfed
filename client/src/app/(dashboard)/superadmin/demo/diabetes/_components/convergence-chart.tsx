"use client";

import { useMemo } from "react";
import { LineChart as LineIcon, TrendingUp } from "lucide-react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import type {
  DemoBaseline,
  DemoPartition,
  DemoRun,
  DemoRunRound,
} from "@/lib/types";

const GLOBAL_CLIENT_ID = -1;

const CLIENT_COLORS = [
  "hsl(174 70% 45%)", // teal
  "hsl(38 90% 55%)", // amber
  "hsl(265 70% 60%)", // violet
  "hsl(200 70% 50%)", // sky
  "hsl(0 70% 60%)", // rose
];

interface ConvergenceChartProps {
  run: DemoRun | null;
  rounds: DemoRunRound[] | undefined;
  baseline: DemoBaseline | undefined;
  partitions: DemoPartition[] | undefined;
  metric: "accuracy" | "loss";
}

export function ConvergenceChart({
  run,
  rounds,
  baseline,
  partitions,
  metric,
}: ConvergenceChartProps) {
  const accessor = metric === "accuracy" ? "val_accuracy" : "val_loss";
  const yLabel = metric === "accuracy" ? "Accuracy" : "Loss";

  const chartData = useMemo(() => {
    if (!rounds || rounds.length === 0) return [];
    const byRound: Record<number, Record<string, number>> = {};
    for (const r of rounds) {
      const v = r[accessor];
      if (typeof v !== "number") continue;
      const slot = (byRound[r.round_num] ??= { round: r.round_num });
      const key =
        r.client_id === GLOBAL_CLIENT_ID ? "global" : `c${r.client_id}`;
      slot[key] = v;
    }
    return Object.values(byRound).sort((a, b) => a.round - b.round);
  }, [rounds, accessor]);

  const clientIds = useMemo(() => {
    if (!partitions) return [];
    return partitions.map((p) => p.client_id);
  }, [partitions]);

  const baselineValue =
    baseline !== undefined
      ? metric === "accuracy"
        ? baseline.accuracy
        : baseline.loss
      : null;

  const isStreaming =
    run && (run.status === "running" || run.status === "pending");

  return (
    <Card>
      <CardHeader>
        <div className="flex items-start justify-between gap-3">
          <div>
            <CardTitle className="flex items-center gap-2 font-heading text-base">
              <LineIcon className="h-4 w-4 text-teal-700" />
              {yLabel} per round (held-out test set)
            </CardTitle>
            <CardDescription>
              {run
                ? `${run.strategy.toUpperCase()} · run #${run.id} · ${run.num_rounds} rounds`
                : "Start a run to populate this chart"}
            </CardDescription>
          </div>
          {baselineValue !== null && (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold text-emerald-800">
              <TrendingUp className="h-3 w-3" />
              Centralised{" "}
              <span className="tabular-nums">
                {metric === "accuracy"
                  ? `${(baselineValue * 100).toFixed(1)}%`
                  : baselineValue.toFixed(3)}
              </span>
            </span>
          )}
        </div>
      </CardHeader>
      <CardContent>
        {!run ? (
          <EmptyChart />
        ) : chartData.length === 0 ? (
          <Skeleton className="h-72 w-full" />
        ) : (
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart
                data={chartData}
                margin={{ top: 8, right: 16, left: -8, bottom: 4 }}
              >
                <CartesianGrid
                  strokeDasharray="3 3"
                  stroke="hsl(var(--border))"
                  vertical={false}
                />
                <XAxis
                  dataKey="round"
                  tick={{ fontSize: 12, fill: "hsl(var(--muted-foreground))" }}
                  label={{
                    value: "Round",
                    position: "insideBottom",
                    offset: -2,
                    fontSize: 11,
                    fill: "hsl(var(--muted-foreground))",
                  }}
                />
                <YAxis
                  domain={
                    metric === "accuracy" ? [0.4, 1] : ["auto", "auto"]
                  }
                  tickFormatter={(v: number) =>
                    metric === "accuracy" ? `${(v * 100).toFixed(0)}%` : v.toFixed(2)
                  }
                  tick={{ fontSize: 12, fill: "hsl(var(--muted-foreground))" }}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "hsl(var(--card))",
                    border: "1px solid hsl(var(--border))",
                    borderRadius: "0.5rem",
                    fontSize: 12,
                  }}
                  formatter={(value) => {
                    const n = typeof value === "number" ? value : Number(value);
                    if (!Number.isFinite(n)) return String(value);
                    return metric === "accuracy"
                      ? `${(n * 100).toFixed(2)}%`
                      : n.toFixed(4);
                  }}
                />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                {baselineValue !== null && (
                  <ReferenceLine
                    y={baselineValue}
                    stroke="hsl(160 60% 40%)"
                    strokeDasharray="5 4"
                    strokeWidth={1.5}
                    label={{
                      value: "Centralised",
                      position: "right",
                      fontSize: 10,
                      fill: "hsl(160 60% 40%)",
                    }}
                  />
                )}
                {clientIds.map((cid, i) => (
                  <Line
                    key={cid}
                    type="monotone"
                    dataKey={`c${cid}`}
                    name={`Hospital ${String.fromCharCode(65 + i)}`}
                    stroke={CLIENT_COLORS[i % CLIENT_COLORS.length]}
                    strokeWidth={1.5}
                    strokeOpacity={0.6}
                    dot={false}
                  />
                ))}
                <Line
                  type="monotone"
                  dataKey="global"
                  name="Global model"
                  stroke="hsl(215 30% 15%)"
                  strokeWidth={2.75}
                  dot={{ r: 3, fill: "hsl(215 30% 15%)" }}
                  isAnimationActive={!isStreaming}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function EmptyChart() {
  return (
    <div className="flex h-72 flex-col items-center justify-center gap-2 rounded-xl border border-dashed border-border/60 bg-muted/20 text-center">
      <LineIcon className="h-6 w-6 text-muted-foreground/60" />
      <p className="text-sm font-medium text-foreground/80">
        No active run yet
      </p>
      <p className="max-w-xs text-xs text-muted-foreground">
        Pick a strategy above to populate this chart with live convergence
        data — values stream in after every federated round.
      </p>
    </div>
  );
}
