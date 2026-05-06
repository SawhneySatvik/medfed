"use client";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type { DemoConfusion } from "@/lib/types";

interface ConfusionMatrixProps {
  matrix: DemoConfusion;
  title?: string;
  caption?: string;
}

/** Render a 2x2 confusion matrix with clinical labels. */
export function ConfusionMatrix({
  matrix,
  title = "Confusion matrix",
  caption,
}: ConfusionMatrixProps) {
  const [[tn, fp], [fn, tp]] = matrix;
  const total = tn + fp + fn + tp || 1;

  const cells = [
    {
      label: "True negative",
      sub: "Actual healthy · predicted healthy",
      n: tn,
      tone: "good",
    },
    {
      label: "False positive",
      sub: "Actual healthy · predicted diabetic",
      n: fp,
      tone: "warn",
    },
    {
      label: "False negative",
      sub: "Actual diabetic · predicted healthy",
      n: fn,
      tone: "bad",
    },
    {
      label: "True positive",
      sub: "Actual diabetic · predicted diabetic",
      n: tp,
      tone: "good",
    },
  ] as const;

  return (
    <Card>
      <CardHeader>
        <CardTitle className="font-heading text-base">{title}</CardTitle>
        {caption && <CardDescription>{caption}</CardDescription>}
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-[auto_1fr_1fr] gap-1 text-xs">
          <div />
          <ColumnHeader label="Predicted: Healthy" />
          <ColumnHeader label="Predicted: Diabetic" />

          <RowHeader label="Actual: Healthy" />
          <Cell {...cells[0]} total={total} />
          <Cell {...cells[1]} total={total} />

          <RowHeader label="Actual: Diabetic" />
          <Cell {...cells[2]} total={total} />
          <Cell {...cells[3]} total={total} />
        </div>
        <div className="mt-3 flex flex-wrap gap-1.5 text-[11px]">
          <SummaryStat
            label="Accuracy"
            value={((tp + tn) / total) * 100}
            unit="%"
          />
          <SummaryStat
            label="Precision"
            value={
              tp + fp > 0 ? (tp / (tp + fp)) * 100 : 0
            }
            unit="%"
          />
          <SummaryStat
            label="Recall"
            value={
              tp + fn > 0 ? (tp / (tp + fn)) * 100 : 0
            }
            unit="%"
          />
          <SummaryStat label="N test" value={total} />
        </div>
      </CardContent>
    </Card>
  );
}

function ColumnHeader({ label }: { label: string }) {
  return (
    <div className="px-2 py-1 text-center text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
      {label}
    </div>
  );
}

function RowHeader({ label }: { label: string }) {
  return (
    <div className="flex items-center justify-end px-2 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
      {label}
    </div>
  );
}

function Cell({
  label,
  sub,
  n,
  total,
  tone,
}: {
  label: string;
  sub: string;
  n: number;
  total: number;
  tone: "good" | "warn" | "bad";
}) {
  const intensity = n / total;
  const tonePalette = {
    good: {
      bg: `rgba(16, 185, 129, ${0.08 + intensity * 0.45})`,
      text: "text-emerald-900",
      border: "border-emerald-200/60",
    },
    warn: {
      bg: `rgba(245, 158, 11, ${0.08 + intensity * 0.45})`,
      text: "text-amber-900",
      border: "border-amber-200/60",
    },
    bad: {
      bg: `rgba(239, 68, 68, ${0.08 + intensity * 0.45})`,
      text: "text-rose-900",
      border: "border-rose-200/60",
    },
  }[tone];
  return (
    <div
      className={`flex flex-col gap-0.5 rounded-lg border ${tonePalette.border} p-3 ${tonePalette.text}`}
      style={{ background: tonePalette.bg }}
    >
      <span className="font-heading text-2xl font-bold tabular-nums">{n}</span>
      <span className="text-[11px] font-semibold">{label}</span>
      <span className="text-[10px] opacity-80">{sub}</span>
    </div>
  );
}

function SummaryStat({
  label,
  value,
  unit,
}: {
  label: string;
  value: number;
  unit?: string;
}) {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-border/60 bg-muted/30 px-2.5 py-1">
      <span className="text-muted-foreground">{label}</span>
      <span className="font-semibold tabular-nums">
        {unit === "%" ? value.toFixed(1) : value}
        {unit ?? ""}
      </span>
    </span>
  );
}
