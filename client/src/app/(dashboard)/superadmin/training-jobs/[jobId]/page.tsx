"use client";

import { useMemo } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, Ban, Brain, Clock, Cpu, Database, Target } from "lucide-react";
import { toast } from "sonner";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { StatusBadge } from "@/components/shared/status-badge";
import { PageHeader } from "@/components/shared/page-header";
import {
  useApplyTrainingJob,
  useCancelTrainingJob,
  useTrainingJob,
  useTrainingJobRounds,
} from "@/lib/hooks/use-training-jobs";
import type { FLClientRound, TrainingJob } from "@/lib/types";

const ACTIVE = new Set(["pending", "running", "aggregating"]);
const PALETTE = [
  "hsl(217 91% 60%)",
  "hsl(142 71% 45%)",
  "hsl(36 88% 55%)",
  "hsl(280 67% 60%)",
  "hsl(0 78% 60%)",
];

export default function TrainingJobDetailPage() {
  const params = useParams();
  const jobId = Number(params.jobId);

  const { data: job, isLoading } = useTrainingJob(jobId);
  const isActive = !!job && ACTIVE.has(job.status);
  const { data: rounds } = useTrainingJobRounds(jobId, isActive);
  const cancel = useCancelTrainingJob();
  const apply = useApplyTrainingJob();

  if (isLoading || !job) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-72" />
        <Skeleton className="h-32" />
        <Skeleton className="h-64" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Job #${job.id}`}
        description={`Cohort: ${job.disease_tag_display_name ?? job.disease_tag_id}`}
      >
        <Button asChild variant="outline" size="sm">
          <Link href="/superadmin/training-jobs">
            <ArrowLeft className="mr-1.5 h-4 w-4" />
            Back
          </Link>
        </Button>
        {ACTIVE.has(job.status) ? (
          <Button
            size="sm"
            variant="destructive"
            disabled={cancel.isPending}
            onClick={() =>
              cancel.mutate(job.id, {
                onSuccess: () => toast.success("Cancellation requested"),
                onError: () => toast.error("Failed to cancel"),
              })
            }
          >
            <Ban className="mr-1.5 h-4 w-4" />
            Cancel
          </Button>
        ) : null}
        {job.status === "completed" ? (
          <Button
            size="sm"
            disabled={apply.isPending}
            onClick={() =>
              apply.mutate(job.id, {
                onSuccess: (data) =>
                  toast.success(
                    `Wrote ${data.flags_written} risk flags (model ${data.model_version})`,
                  ),
                onError: (err: unknown) => {
                  const message =
                    (err as { response?: { data?: { message?: string } } })
                      ?.response?.data?.message ?? "Failed to apply model";
                  toast.error(message);
                },
              })
            }
          >
            <Brain className="mr-1.5 h-4 w-4" />
            {apply.isPending ? "Applying…" : "Apply model"}
          </Button>
        ) : null}
      </PageHeader>

      <JobSummary job={job} />

      <RoundsCard job={job} rounds={rounds ?? []} />

      <CohortSnapshotCard job={job} />

      {job.status === "failed" && job.error_message ? (
        <Card className="border-destructive">
          <CardContent className="p-4">
            <p className="text-sm font-medium text-destructive">Error</p>
            <p className="font-mono text-xs">{job.error_message}</p>
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}

function JobSummary({ job }: { job: TrainingJob }) {
  const finalAcc = job.metrics?.final
    ? `${(job.metrics.final.accuracy * 100).toFixed(1)}%`
    : "—";
  const finalLoss = job.metrics?.final
    ? job.metrics.final.loss.toFixed(3)
    : "—";

  return (
    <Card>
      <CardContent className="grid gap-4 p-4 md:grid-cols-4">
        <Stat
          icon={Cpu}
          label="Strategy"
          value={job.strategy.toUpperCase()}
          sub={`lr=${job.learning_rate} · bs=${job.batch_size}`}
        />
        <Stat
          icon={Clock}
          label="Status"
          valueNode={<StatusBadge status={job.status} />}
          sub={`${job.num_rounds} rounds × ${job.local_epochs} epochs`}
        />
        <Stat
          icon={Target}
          label="Final accuracy"
          value={finalAcc}
          sub={`loss ${finalLoss}`}
        />
        <Stat
          icon={Database}
          label="Model"
          value={job.model_version ?? "—"}
          sub={job.model_path ?? "Pending"}
        />
      </CardContent>
    </Card>
  );
}

function RoundsCard({
  job,
  rounds,
}: {
  job: TrainingJob;
  rounds: FLClientRound[];
}) {
  const chartData = useMemo(() => {
    if (rounds.length === 0) return [];
    // Pivot rows so each x is a round and each hospital becomes its own line.
    const byRound: Record<number, Record<string, number>> = {};
    const hospitalIds = new Set<number>();
    for (const r of rounds) {
      hospitalIds.add(r.hospital_id);
      byRound[r.round_num] = byRound[r.round_num] ?? { round: r.round_num };
      const key = `h${r.hospital_id}_loss`;
      if (typeof r.val_loss === "number") {
        byRound[r.round_num][key] = r.val_loss;
      }
    }
    // Add the global round loss when present.
    if (job.metrics?.rounds) {
      for (const m of job.metrics.rounds) {
        const r = byRound[m.round] ?? { round: m.round };
        r.global_loss = m.global.loss;
        byRound[m.round] = r;
      }
    }
    return Object.values(byRound).sort((a, b) => a.round - b.round);
  }, [rounds, job.metrics]);

  const hospitalIds = useMemo(
    () => Array.from(new Set(rounds.map((r) => r.hospital_id))).sort((a, b) => a - b),
    [rounds],
  );

  return (
    <Card>
      <CardHeader>
        <CardTitle className="font-heading text-base">
          Validation loss per round
        </CardTitle>
      </CardHeader>
      <CardContent>
        {chartData.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            No round telemetry yet.{" "}
            {ACTIVE.has(job.status) ? "Polling…" : ""}
          </p>
        ) : (
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData} margin={{ top: 10, right: 16, left: -8, bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                <XAxis
                  dataKey="round"
                  tick={{ fontSize: 12, fill: "hsl(var(--muted-foreground))" }}
                />
                <YAxis
                  tick={{ fontSize: 12, fill: "hsl(var(--muted-foreground))" }}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "hsl(var(--card))",
                    border: "1px solid hsl(var(--border))",
                    borderRadius: "0.5rem",
                    fontSize: 12,
                  }}
                />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                {hospitalIds.map((hid, i) => (
                  <Line
                    key={hid}
                    type="monotone"
                    dataKey={`h${hid}_loss`}
                    name={`Hospital ${hid}`}
                    stroke={PALETTE[i % PALETTE.length]}
                    strokeWidth={1.5}
                    dot={false}
                  />
                ))}
                <Line
                  type="monotone"
                  dataKey="global_loss"
                  name="Global"
                  stroke="hsl(0 0% 25%)"
                  strokeWidth={2.5}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function CohortSnapshotCard({ job }: { job: TrainingJob }) {
  const snap = job.cohort_snapshot ?? {};
  const entries = Object.entries(snap).sort(
    (a, b) => Number(a[0]) - Number(b[0]),
  );
  if (entries.length === 0) return null;
  return (
    <Card>
      <CardHeader>
        <CardTitle className="font-heading text-base">Cohort snapshot</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="grid gap-2 sm:grid-cols-3">
          {entries.map(([hid, info]) => (
            <div
              key={hid}
              className="flex items-center justify-between rounded-md border p-3"
            >
              <span className="text-sm font-medium">Hospital {hid}</span>
              <span className="font-mono text-xs">
                {info.raw} pts · {info.eligible ? "eligible" : "below threshold"}
              </span>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}

function Stat({
  icon: Icon,
  label,
  value,
  valueNode,
  sub,
}: {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  value?: string;
  valueNode?: React.ReactNode;
  sub?: string;
}) {
  return (
    <div className="flex items-center gap-3">
      <div className="rounded-md bg-primary/10 p-2 text-primary">
        <Icon className="h-4 w-4" />
      </div>
      <div className="min-w-0 space-y-0.5">
        <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
          {label}
        </p>
        <div className="truncate text-base font-semibold">
          {valueNode ?? value}
        </div>
        {sub ? (
          <p className="truncate text-xs text-muted-foreground">{sub}</p>
        ) : null}
      </div>
    </div>
  );
}
