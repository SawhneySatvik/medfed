"use client";

import { useState } from "react";
import { BedDouble, Plus } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { PageHeader } from "@/components/shared/page-header";
import { EmptyState } from "@/components/shared/empty-state";
import {
  useBeds,
  useBedSummary,
  useCreateBed,
  useAdmitPatient,
  useDischargePatient,
} from "@/lib/hooks/use-beds";
import type { Bed } from "@/lib/types";
import { cn } from "@/lib/utils";

const BED_TYPE_OPTIONS = ["general", "semi_private", "private", "icu"] as const;

const bedStatusBorder: Record<string, string> = {
  available: "border-green-500",
  occupied: "border-red-500",
  maintenance: "border-gray-400",
  reserved: "border-yellow-500",
};

const bedStatusBg: Record<string, string> = {
  available: "bg-green-50 dark:bg-green-950/20",
  occupied: "bg-red-50 dark:bg-red-950/20",
  maintenance: "bg-gray-50 dark:bg-gray-950/20",
  reserved: "bg-yellow-50 dark:bg-yellow-950/20",
};

function formatBedType(type: string): string {
  return type
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

/* ── Admit Dialog ───────────────────────────────────── */
function AdmitDialog({ bed }: { bed: Bed }) {
  const [open, setOpen] = useState(false);
  const admitMutation = useAdmitPatient();

  function handleAdmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    admitMutation.mutate(
      {
        bedId: bed.id,
        data: {
          patient_id: Number(fd.get("patient_id")),
          doctor_id: Number(fd.get("doctor_id")),
          diagnosis: (fd.get("diagnosis") as string) || undefined,
        },
      },
      {
        onSuccess: () => {
          toast.success(`Patient admitted to bed ${bed.bed_number}`);
          setOpen(false);
        },
        onError: () => {
          toast.error("Failed to admit patient");
        },
      }
    );
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button size="sm" variant="outline" className="w-full">
          Admit
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>
            Admit Patient to Bed {bed.bed_number}
          </DialogTitle>
          <DialogDescription>
            Ward: {bed.ward_name} | Type: {formatBedType(bed.bed_type)}
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleAdmit} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor={`patient-${bed.id}`}>Patient ID</Label>
            <Input
              id={`patient-${bed.id}`}
              name="patient_id"
              type="number"
              required
              min={1}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor={`doctor-${bed.id}`}>Doctor ID</Label>
            <Input
              id={`doctor-${bed.id}`}
              name="doctor_id"
              type="number"
              required
              min={1}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor={`diagnosis-${bed.id}`}>Diagnosis</Label>
            <Textarea
              id={`diagnosis-${bed.id}`}
              name="diagnosis"
              placeholder="Enter diagnosis..."
              rows={3}
            />
          </div>
          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={() => setOpen(false)}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={admitMutation.isPending}>
              {admitMutation.isPending ? "Admitting..." : "Admit Patient"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

/* ── Discharge Button ───────────────────────────────── */
function DischargeButton({ bed }: { bed: Bed }) {
  const dischargeMutation = useDischargePatient();

  function handleDischarge() {
    dischargeMutation.mutate(bed.id, {
      onSuccess: () => {
        toast.success(`Patient discharged from bed ${bed.bed_number}`);
      },
      onError: () => {
        toast.error("Failed to discharge patient");
      },
    });
  }

  return (
    <Button
      size="sm"
      variant="destructive"
      className="w-full"
      disabled={dischargeMutation.isPending}
      onClick={handleDischarge}
    >
      {dischargeMutation.isPending ? "Discharging..." : "Discharge"}
    </Button>
  );
}

/* ── Add Bed Dialog ─────────────────────────────────── */
function AddBedDialog() {
  const [open, setOpen] = useState(false);
  const createBed = useCreateBed();

  function handleCreate(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    createBed.mutate(
      {
        ward_name: fd.get("ward_name") as string,
        bed_number: fd.get("bed_number") as string,
        bed_type: fd.get("bed_type") as string,
      },
      {
        onSuccess: () => {
          toast.success("Bed created successfully");
          setOpen(false);
        },
        onError: () => {
          toast.error("Failed to create bed");
        },
      }
    );
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button>
          <Plus className="mr-2 h-4 w-4" />
          Add Bed
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Add New Bed</DialogTitle>
          <DialogDescription>
            Add a new bed to a ward in the hospital.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleCreate} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="ward_name">Ward Name</Label>
            <Input id="ward_name" name="ward_name" required />
          </div>
          <div className="space-y-2">
            <Label htmlFor="bed_number">Bed Number</Label>
            <Input id="bed_number" name="bed_number" required />
          </div>
          <div className="space-y-2">
            <Label htmlFor="bed_type">Bed Type</Label>
            <Select name="bed_type" defaultValue="general">
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {BED_TYPE_OPTIONS.map((t) => (
                  <SelectItem key={t} value={t}>
                    {formatBedType(t)}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={() => setOpen(false)}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={createBed.isPending}>
              {createBed.isPending ? "Creating..." : "Create Bed"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

/* ── Main Page ──────────────────────────────────────── */
export default function AdminBedsPage() {
  const { data: summaryData, isLoading: summaryLoading } = useBedSummary();
  const { data: bedData, isLoading: bedsLoading } = useBeds({ per_page: 100 });

  const wards = summaryData?.wards ?? [];
  const beds = bedData?.items ?? [];

  // Group beds by ward
  const bedsByWard = beds.reduce<Record<string, Bed[]>>((acc, bed) => {
    if (!acc[bed.ward_name]) acc[bed.ward_name] = [];
    acc[bed.ward_name].push(bed);
    return acc;
  }, {});

  const isLoading = summaryLoading || bedsLoading;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Bed Board"
        description="Monitor bed availability and manage ward assignments"
      >
        <AddBedDialog />
      </PageHeader>

      {/* Ward summary cards */}
      {summaryLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-24 w-full" />
          ))}
        </div>
      ) : wards.length > 0 ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {wards.map((ward) => (
            <Card key={ward.ward_name}>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium">
                  {ward.ward_name}
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-baseline gap-1 text-2xl font-bold">
                  {ward.available}
                  <span className="text-sm font-normal text-muted-foreground">
                    / {ward.total} available
                  </span>
                </div>
                <p className="mt-1 text-xs text-muted-foreground">
                  {ward.occupied} occupied
                </p>
              </CardContent>
            </Card>
          ))}
        </div>
      ) : null}

      {/* Bed grid grouped by ward */}
      {isLoading ? (
        <div className="space-y-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-32 w-full" />
          ))}
        </div>
      ) : beds.length === 0 ? (
        <EmptyState
          icon={BedDouble}
          title="No beds configured"
          description="Add beds to start managing the bed board"
        />
      ) : (
        <div className="space-y-6">
          {Object.entries(bedsByWard).map(([wardName, wardBeds]) => (
            <div key={wardName}>
              <h3 className="mb-3 text-lg font-semibold">{wardName}</h3>
              <div className="grid gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6">
                {wardBeds.map((bed) => (
                  <div
                    key={bed.id}
                    className={cn(
                      "flex flex-col gap-2 rounded-lg border-2 p-3",
                      bedStatusBorder[bed.status] ?? "border-gray-300",
                      bedStatusBg[bed.status] ?? "bg-gray-50"
                    )}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-bold">
                        {bed.bed_number}
                      </span>
                      <span className="text-xs capitalize text-muted-foreground">
                        {bed.status}
                      </span>
                    </div>
                    <span className="text-xs text-muted-foreground">
                      {formatBedType(bed.bed_type)}
                    </span>
                    {bed.current_patient_id && (
                      <span className="text-xs text-muted-foreground">
                        Patient #{bed.current_patient_id}
                      </span>
                    )}

                    {/* Actions */}
                    {bed.status === "available" && <AdmitDialog bed={bed} />}
                    {bed.status === "occupied" && <DischargeButton bed={bed} />}
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
