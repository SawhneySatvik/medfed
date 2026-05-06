"use client";

import { Hospital, Users } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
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
import type { DemoDataset } from "@/lib/types";

interface DatasetSummaryProps {
  dataset: DemoDataset | undefined;
  isLoading: boolean;
}

export function DatasetSummary({ dataset, isLoading }: DatasetSummaryProps) {
  if (isLoading || !dataset) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="font-heading text-base">
            Dataset partition
          </CardTitle>
        </CardHeader>
        <CardContent>
          <Skeleton className="h-48 w-full" />
        </CardContent>
      </Card>
    );
  }

  const chartData = dataset.partitions.map((p) => ({
    name: p.label.split("—")[0].trim(),
    Diabetic: p.n_positive,
    Healthy: p.n_negative,
    age: `${p.age_min}–${p.age_max}`,
    glucose: p.glucose_mean,
    n: p.n_total,
    rate: p.positive_rate,
  }));

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between gap-2">
          <div>
            <CardTitle className="font-heading text-base">
              Dataset partition
            </CardTitle>
            <CardDescription>
              Non-IID split by patient-age tertile · {dataset.train_size} train
              · {dataset.test_size} test (held-out)
            </CardDescription>
          </div>
          <span className="rounded-full border border-border/60 bg-muted/40 px-2.5 py-1 text-[11px] font-medium tabular-nums">
            {dataset.total_rows} rows
          </span>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid gap-2 sm:grid-cols-3">
          {dataset.partitions.map((p, i) => (
            <PartitionTile key={p.client_id} partition={p} accent={i} />
          ))}
        </div>
        <div className="h-56 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={chartData}
              margin={{ top: 4, right: 8, left: -12, bottom: 4 }}
            >
              <CartesianGrid
                strokeDasharray="3 3"
                stroke="hsl(var(--border))"
                vertical={false}
              />
              <XAxis
                dataKey="name"
                tick={{ fontSize: 11, fill: "hsl(var(--muted-foreground))" }}
              />
              <YAxis
                tick={{ fontSize: 11, fill: "hsl(var(--muted-foreground))" }}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: "hsl(var(--card))",
                  border: "1px solid hsl(var(--border))",
                  borderRadius: "0.5rem",
                  fontSize: 12,
                }}
              />
              <Legend wrapperStyle={{ fontSize: 11, paddingTop: 4 }} />
              <Bar
                dataKey="Healthy"
                stackId="cohort"
                fill="hsl(174 50% 70%)"
                radius={[0, 0, 0, 0]}
              >
                {chartData.map((_, i) => (
                  <Cell key={i} />
                ))}
              </Bar>
              <Bar
                dataKey="Diabetic"
                stackId="cohort"
                fill="hsl(0 70% 60%)"
                radius={[6, 6, 0, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  );
}

function PartitionTile({
  partition,
  accent,
}: {
  partition: DemoDataset["partitions"][number];
  accent: number;
}) {
  const accents = [
    "from-teal-500/15 to-teal-500/5 border-teal-200/70",
    "from-amber-500/15 to-amber-500/5 border-amber-200/70",
    "from-violet-500/15 to-violet-500/5 border-violet-200/70",
  ];
  return (
    <div
      className={`rounded-xl border bg-gradient-to-br ${accents[accent % accents.length]} p-3`}
    >
      <div className="flex items-center justify-between gap-2">
        <p className="text-[12px] font-semibold tracking-tight text-foreground">
          {partition.label}
        </p>
        <Hospital className="h-3.5 w-3.5 text-muted-foreground" />
      </div>
      <div className="mt-2 flex items-baseline gap-2">
        <span className="font-heading text-2xl font-semibold tabular-nums">
          {partition.n_total}
        </span>
        <span className="text-[11px] text-muted-foreground">patients</span>
      </div>
      <div className="mt-2 grid grid-cols-2 gap-y-1 text-[11px]">
        <span className="text-muted-foreground">Age range</span>
        <span className="text-right font-medium tabular-nums">
          {partition.age_min}–{partition.age_max}
        </span>
        <span className="text-muted-foreground inline-flex items-center gap-1">
          <Users className="h-3 w-3" />
          Diabetic
        </span>
        <span className="text-right font-medium tabular-nums">
          {partition.n_positive} ·{" "}
          {(partition.positive_rate * 100).toFixed(0)}%
        </span>
        <span className="text-muted-foreground">Mean glucose</span>
        <span className="text-right font-medium tabular-nums">
          {partition.glucose_mean.toFixed(1)}
        </span>
      </div>
    </div>
  );
}
