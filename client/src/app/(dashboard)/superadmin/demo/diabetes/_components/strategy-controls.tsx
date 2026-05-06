"use client";

import { useState } from "react";
import {
  ChevronDown,
  Loader2,
  Play,
  Square,
  Sparkles,
} from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  isDemoRunActive,
  useCancelDemoRun,
  useCreateDemoRun,
} from "@/lib/hooks/use-demo-fl";
import type { DemoRun, DemoStrategy } from "@/lib/types";

interface StrategyControlsProps {
  activeRun: DemoRun | null;
  onRunStarted: (id: number) => void;
}

export function StrategyControls({
  activeRun,
  onRunStarted,
}: StrategyControlsProps) {
  const [advancedOpen, setAdvancedOpen] = useState(false);
  const [numRounds, setNumRounds] = useState(10);
  const [localEpochs, setLocalEpochs] = useState(2);
  const [learningRate, setLearningRate] = useState(0.01);

  const create = useCreateDemoRun();
  const cancel = useCancelDemoRun();

  const isRunning = isDemoRunActive(activeRun?.status);
  const startDisabled = isRunning || create.isPending;

  const handleStart = async (strategy: DemoStrategy) => {
    try {
      const run = await create.mutateAsync({
        strategy,
        num_rounds: numRounds,
        local_epochs: localEpochs,
        learning_rate: learningRate,
      });
      onRunStarted(run.id);
      toast.success(
        `Started ${strategy === "fedavg" ? "FedAvg" : "FedProx"} run`,
      );
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { message?: string } } })?.response
          ?.data?.message ??
        (err as Error)?.message ??
        "Failed to start run";
      toast.error(msg);
    }
  };

  const handleCancel = async () => {
    if (!activeRun) return;
    try {
      await cancel.mutateAsync(activeRun.id);
      toast.success("Cancelling run…");
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { message?: string } } })?.response
          ?.data?.message ?? "Failed to cancel";
      toast.error(msg);
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle className="font-heading text-base">
          Run a federated training session
        </CardTitle>
        <CardDescription>
          Each round: every hospital trains locally, the coordinator averages
          weights, the global model is evaluated on the held-out test set.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="grid gap-2 sm:grid-cols-2">
          <RunButton
            label="Run FedAvg"
            description="Vanilla weighted averaging"
            disabled={startDisabled}
            loading={create.isPending && create.variables?.strategy === "fedavg"}
            accent="from-teal-600 to-teal-700"
            onClick={() => handleStart("fedavg")}
          />
          <RunButton
            label="Run FedProx"
            description="Proximal regularisation for non-IID"
            disabled={startDisabled}
            loading={
              create.isPending && create.variables?.strategy === "fedprox"
            }
            accent="from-violet-600 to-violet-700"
            onClick={() => handleStart("fedprox")}
          />
        </div>

        {isRunning && activeRun && (
          <div className="flex items-center justify-between gap-3 rounded-xl border border-amber-200/70 bg-amber-50/60 px-3 py-2 text-xs">
            <div className="flex items-center gap-2 text-amber-900">
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
              <span>
                Run #{activeRun.id} ·{" "}
                <strong className="uppercase tracking-wide">
                  {activeRun.strategy}
                </strong>{" "}
                · status <strong>{activeRun.status}</strong>
              </span>
            </div>
            <Button
              size="sm"
              variant="outline"
              onClick={handleCancel}
              disabled={cancel.isPending}
              className="h-7 rounded-full border-amber-300 bg-white text-[11px] hover:bg-amber-50"
            >
              <Square className="mr-1 h-3 w-3 fill-current" />
              Cancel
            </Button>
          </div>
        )}

        <button
          type="button"
          onClick={() => setAdvancedOpen((v) => !v)}
          className="flex w-full items-center justify-between rounded-lg border border-dashed border-border/70 bg-muted/30 px-3 py-2 text-xs text-muted-foreground transition-colors hover:bg-muted/50"
        >
          <span className="flex items-center gap-1.5">
            <Sparkles className="h-3 w-3" />
            Advanced hyperparameters
          </span>
          <ChevronDown
            className={`h-3.5 w-3.5 transition-transform ${advancedOpen ? "rotate-180" : ""}`}
          />
        </button>

        {advancedOpen && (
          <div className="grid gap-3 rounded-lg border bg-card p-3 sm:grid-cols-3">
            <Field
              label="Rounds"
              hint="Federated rounds"
              value={numRounds}
              onChange={(v) => setNumRounds(Math.max(1, Math.min(30, v)))}
              min={1}
              max={30}
              disabled={isRunning}
            />
            <Field
              label="Local epochs"
              hint="Per-client per-round"
              value={localEpochs}
              onChange={(v) => setLocalEpochs(Math.max(1, Math.min(10, v)))}
              min={1}
              max={10}
              disabled={isRunning}
            />
            <Field
              label="Learning rate"
              hint="Adam, all clients"
              value={learningRate}
              step={0.001}
              onChange={(v) => setLearningRate(Math.max(0.0001, v))}
              min={0.0001}
              disabled={isRunning}
            />
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function RunButton({
  label,
  description,
  accent,
  disabled,
  loading,
  onClick,
}: {
  label: string;
  description: string;
  accent: string;
  disabled: boolean;
  loading: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className={`group relative flex flex-col items-start gap-1 overflow-hidden rounded-xl bg-gradient-to-br ${accent} p-4 text-left text-white shadow-sm shadow-teal-700/10 ring-1 ring-inset ring-white/10 transition-all hover:-translate-y-px hover:shadow-md disabled:pointer-events-none disabled:opacity-60`}
    >
      <span
        aria-hidden
        className="pointer-events-none absolute -right-6 -top-6 h-20 w-20 rounded-full bg-white/10 blur-xl"
      />
      <span className="flex items-center gap-2 text-[15px] font-semibold tracking-tight">
        {loading ? (
          <Loader2 className="h-4 w-4 animate-spin" />
        ) : (
          <Play className="h-4 w-4 fill-current" />
        )}
        {label}
      </span>
      <span className="text-[12px] text-white/85">{description}</span>
    </button>
  );
}

function Field({
  label,
  hint,
  value,
  onChange,
  min,
  max,
  step,
  disabled,
}: {
  label: string;
  hint?: string;
  value: number;
  onChange: (v: number) => void;
  min?: number;
  max?: number;
  step?: number;
  disabled?: boolean;
}) {
  return (
    <div className="space-y-1.5">
      <Label className="text-[11px]">{label}</Label>
      <Input
        type="number"
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        min={min}
        max={max}
        step={step ?? 1}
        disabled={disabled}
        className="h-8 text-xs"
      />
      {hint && (
        <p className="text-[10px] text-muted-foreground">{hint}</p>
      )}
    </div>
  );
}
