"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { Activity, AlertCircle, Brain, Building2, CheckCircle2, Users } from "lucide-react";
import { toast } from "sonner";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { PageHeader } from "@/components/shared/page-header";
import { EmptyState } from "@/components/shared/empty-state";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useDiseaseTags } from "@/lib/hooks/use-disease-tags";
import { useCohortBreakdown } from "@/lib/hooks/use-cohort";
import { useCreateTrainingJob } from "@/lib/hooks/use-training-jobs";
import type { CohortBreakdown, FLStrategy } from "@/lib/types";

const ELIGIBLE_BAR = "hsl(142 71% 45%)"; // emerald-ish
const INELIGIBLE_BAR = "hsl(217 19% 60%)"; // muted slate
const EMPTY_BAR = "hsl(217 19% 80%)";

export default function SuperAdminCohortsPage() {
  const { data: tagList, isLoading: tagsLoading } = useDiseaseTags({
    is_active: true,
    per_page: 200,
  });

  const tags = useMemo(() => tagList?.items ?? [], [tagList]);
  const [selectedId, setSelectedId] = useState<string>("");

  // Default to the first tag as soon as the list loads.
  useEffect(() => {
    if (!selectedId && tags.length > 0) setSelectedId(String(tags[0].id));
  }, [tags, selectedId]);

  const tagId = selectedId ? Number(selectedId) : null;
  const { data: cohort, isLoading: cohortLoading } = useCohortBreakdown(tagId);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Cohorts"
        description="Patients per hospital for each disease tag — drives federated training eligibility"
      />

      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="font-heading text-base">Disease tag</CardTitle>
        </CardHeader>
        <CardContent>
          {tagsLoading ? (
            <Skeleton className="h-10 w-72" />
          ) : tags.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No active disease tags. Create one in{" "}
              <a className="underline" href="/superadmin/disease-tags">
                Disease Tags
              </a>{" "}
              first.
            </p>
          ) : (
            <Select value={selectedId} onValueChange={setSelectedId}>
              <SelectTrigger className="max-w-sm">
                <SelectValue placeholder="Pick a tag" />
              </SelectTrigger>
              <SelectContent className="max-h-72">
                {tags.map((t) => (
                  <SelectItem key={t.id} value={String(t.id)}>
                    <div className="flex items-baseline gap-2">
                      <span>{t.display_name}</span>
                      <span className="font-mono text-[11px] text-muted-foreground">
                        {t.slug}
                      </span>
                    </div>
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          )}
        </CardContent>
      </Card>

      {tagId === null ? null : cohortLoading ? (
        <div className="grid gap-4 md:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-24" />
          ))}
        </div>
      ) : cohort ? (
        <CohortDetail cohort={cohort} />
      ) : (
        <EmptyState
          icon={AlertCircle}
          title="Couldn't load cohort"
          description="Try selecting the tag again."
        />
      )}
    </div>
  );
}

function CohortDetail({ cohort }: { cohort: CohortBreakdown }) {
  const { total_patients, hospitals_with_data, eligible_hospitals, by_hospital } =
    cohort;
  const [trainOpen, setTrainOpen] = useState(false);

  const chartData = by_hospital.map((row) => ({
    name: row.hospital_name,
    count: row.patient_count,
    eligible: row.eligible,
  }));

  const maxCount = Math.max(0, ...chartData.map((d) => d.count));

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-end">
        <Button
          disabled={!cohort.eligible_for_training}
          onClick={() => setTrainOpen(true)}
        >
          <Brain className="mr-1.5 h-4 w-4" />
          {cohort.eligible_for_training
            ? "Train federated model"
            : "Need ≥2 eligible hospitals"}
        </Button>
      </div>

      <TrainCohortDialog
        cohort={cohort}
        open={trainOpen}
        onOpenChange={setTrainOpen}
      />

      <div className="grid gap-4 md:grid-cols-4">
        <KpiCard
          icon={Users}
          label="Total tagged patients"
          value={total_patients.toLocaleString()}
        />
        <KpiCard
          icon={Building2}
          label="Hospitals with data"
          value={`${hospitals_with_data} / ${by_hospital.length}`}
        />
        <KpiCard
          icon={CheckCircle2}
          label={`Eligible hospitals (≥${cohort.min_patients_per_hospital} pts)`}
          value={eligible_hospitals.toString()}
        />
        <KpiCard
          icon={Activity}
          label="FL training"
          value={cohort.eligible_for_training ? "Eligible" : "Not yet"}
          highlight={cohort.eligible_for_training ? "ok" : "warn"}
        />
      </div>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="font-heading text-base">
            {cohort.disease_tag_display_name} — patients per hospital
          </CardTitle>
        </CardHeader>
        <CardContent className="pt-2">
          {chartData.length === 0 ? (
            <EmptyState
              icon={Building2}
              title="No hospitals registered"
              description="Add hospitals first to see breakdowns."
            />
          ) : (
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={chartData}
                  margin={{ top: 8, right: 16, left: -8, bottom: 8 }}
                >
                  <CartesianGrid
                    strokeDasharray="3 3"
                    stroke="hsl(var(--border))"
                    vertical={false}
                  />
                  <XAxis
                    dataKey="name"
                    tick={{ fontSize: 12, fill: "hsl(var(--muted-foreground))" }}
                    interval={0}
                    angle={chartData.length > 4 ? -15 : 0}
                    height={chartData.length > 4 ? 50 : 30}
                  />
                  <YAxis
                    allowDecimals={false}
                    domain={[0, Math.max(maxCount + 1, 5)]}
                    tick={{ fontSize: 12, fill: "hsl(var(--muted-foreground))" }}
                  />
                  <Tooltip
                    cursor={{ fill: "hsl(var(--muted))", opacity: 0.5 }}
                    contentStyle={{
                      backgroundColor: "hsl(var(--card))",
                      border: "1px solid hsl(var(--border))",
                      borderRadius: "0.5rem",
                      fontSize: 13,
                    }}
                    formatter={(value, _name, item) => {
                      const numericValue = Number(value ?? 0);
                      const p = (item as { payload?: { eligible: boolean } })
                        ?.payload;
                      return [
                        `${numericValue} patient${numericValue === 1 ? "" : "s"}${
                          p?.eligible ? " ✓ eligible" : ""
                        }`,
                        "Count",
                      ];
                    }}
                  />
                  <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                    {chartData.map((entry, i) => (
                      <Cell
                        key={`c-${i}`}
                        fill={
                          entry.count === 0
                            ? EMPTY_BAR
                            : entry.eligible
                              ? ELIGIBLE_BAR
                              : INELIGIBLE_BAR
                        }
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
          <p className="mt-3 text-xs text-muted-foreground">
            Green = hospital meets the eligibility threshold (≥
            {cohort.min_patients_per_hospital} tagged patients). Grey = below
            threshold or no data.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}

function TrainCohortDialog({
  cohort,
  open,
  onOpenChange,
}: {
  cohort: CohortBreakdown;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const router = useRouter();
  const create = useCreateTrainingJob();

  const [strategy, setStrategy] = useState<FLStrategy>("fedavg");
  const [numRounds, setNumRounds] = useState(5);
  const [localEpochs, setLocalEpochs] = useState(2);
  const [learningRate, setLearningRate] = useState(0.005);
  const [batchSize, setBatchSize] = useState(8);
  const [autoApply, setAutoApply] = useState(true);
  const [dpEnabled, setDpEnabled] = useState(false);
  const [dpNoise, setDpNoise] = useState(1.0);

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    create.mutate(
      {
        disease_tag_id: cohort.disease_tag_id,
        strategy,
        num_rounds: numRounds,
        local_epochs: localEpochs,
        learning_rate: learningRate,
        batch_size: batchSize,
        min_clients: 2,
        min_patients_per_client: cohort.min_patients_per_hospital,
        auto_apply: autoApply,
        dp_enabled: dpEnabled,
        dp_noise_multiplier: dpEnabled ? dpNoise : undefined,
      },
      {
        onSuccess: (job) => {
          toast.success(`Training job #${job.id} started`);
          onOpenChange(false);
          router.push(`/superadmin/training-jobs/${job.id}`);
        },
        onError: (err: unknown) => {
          const message =
            (err as { response?: { data?: { message?: string } } })?.response
              ?.data?.message ?? "Failed to start training job";
          toast.error(message);
        },
      },
    );
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <form onSubmit={submit}>
          <DialogHeader>
            <DialogTitle>Train federated model</DialogTitle>
            <DialogDescription>
              {cohort.disease_tag_display_name} · {cohort.eligible_hospitals}{" "}
              eligible hospitals · {cohort.total_patients} tagged patients
            </DialogDescription>
          </DialogHeader>

          <div className="grid gap-4 py-4">
            <div className="grid gap-2">
              <Label>Strategy</Label>
              <Select
                value={strategy}
                onValueChange={(v) => setStrategy(v as FLStrategy)}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="fedavg">FedAvg</SelectItem>
                  <SelectItem value="fedprox">FedProx</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="grid gap-2">
                <Label htmlFor="rounds">Rounds</Label>
                <Input
                  id="rounds"
                  type="number"
                  min={1}
                  max={50}
                  value={numRounds}
                  onChange={(e) => setNumRounds(Number(e.target.value))}
                />
              </div>
              <div className="grid gap-2">
                <Label htmlFor="epochs">Local epochs / round</Label>
                <Input
                  id="epochs"
                  type="number"
                  min={1}
                  max={20}
                  value={localEpochs}
                  onChange={(e) => setLocalEpochs(Number(e.target.value))}
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="grid gap-2">
                <Label htmlFor="lr">Learning rate</Label>
                <Input
                  id="lr"
                  type="number"
                  step="0.0001"
                  min={0.00001}
                  value={learningRate}
                  onChange={(e) => setLearningRate(Number(e.target.value))}
                />
              </div>
              <div className="grid gap-2">
                <Label htmlFor="bs">Batch size</Label>
                <Input
                  id="bs"
                  type="number"
                  min={1}
                  max={256}
                  value={batchSize}
                  onChange={(e) => setBatchSize(Number(e.target.value))}
                />
              </div>
            </div>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={autoApply}
                onChange={(e) => setAutoApply(e.target.checked)}
              />
              Auto-apply model: write risk flags after training completes
            </label>
            <div className="rounded-md border bg-muted/40 p-3">
              <label className="flex items-center gap-2 text-sm font-medium">
                <input
                  type="checkbox"
                  checked={dpEnabled}
                  onChange={(e) => setDpEnabled(e.target.checked)}
                />
                Differential privacy (Gaussian noise on client weight deltas)
              </label>
              {dpEnabled ? (
                <div className="mt-3 grid gap-2">
                  <Label htmlFor="dp-noise">Noise multiplier</Label>
                  <Input
                    id="dp-noise"
                    type="number"
                    step="0.1"
                    min={0.1}
                    max={10}
                    value={dpNoise}
                    onChange={(e) => setDpNoise(Number(e.target.value))}
                  />
                  <p className="text-xs text-muted-foreground">
                    Higher = more noise, smaller ε (more private). 1.0 ≈ ε≈8
                    (loose), 4.0 ≈ ε≈2, 8.0 ≈ ε≈1. Tanks accuracy on tiny
                    cohorts — toggle off for the convergence demo.
                  </p>
                </div>
              ) : null}
            </div>
          </div>

          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
              disabled={create.isPending}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={create.isPending}>
              {create.isPending ? "Starting…" : "Start training"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

function KpiCard({
  icon: Icon,
  label,
  value,
  highlight,
}: {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  value: string;
  highlight?: "ok" | "warn";
}) {
  const valueClass =
    highlight === "ok"
      ? "text-emerald-600"
      : highlight === "warn"
        ? "text-amber-600"
        : "text-foreground";
  return (
    <Card>
      <CardContent className="flex items-center gap-3 py-5">
        <div className="rounded-md bg-primary/10 p-2 text-primary">
          <Icon className="h-4 w-4" />
        </div>
        <div className="space-y-0.5">
          <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
            {label}
          </p>
          <p className={`text-2xl font-semibold ${valueClass}`}>{value}</p>
        </div>
      </CardContent>
    </Card>
  );
}
