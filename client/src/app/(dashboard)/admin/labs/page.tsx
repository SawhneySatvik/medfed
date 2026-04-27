"use client";

import { useState } from "react";
import {
  useQuery,
  useMutation,
  useQueryClient,
} from "@tanstack/react-query";
import { FlaskConical } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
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
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Skeleton } from "@/components/ui/skeleton";
import { StatusBadge } from "@/components/shared/status-badge";
import { PageHeader } from "@/components/shared/page-header";
import { EmptyState } from "@/components/shared/empty-state";
import {
  getLabOrders,
  updateLabStatus,
  uploadLabResults,
} from "@/lib/api/labs";
import { formatDate } from "@/lib/utils/format";
import { queryKeys } from "@/lib/constants/query-keys";
import type { LabOrderStatus } from "@/lib/types";

const STATUS_OPTIONS = [
  "all",
  "ordered",
  "sample_collected",
  "processing",
  "completed",
  "cancelled",
] as const;

const NEXT_STATUS: Partial<Record<LabOrderStatus, LabOrderStatus>> = {
  ordered: "sample_collected",
  sample_collected: "processing",
  processing: "completed",
};

function nextStatusLabel(status: LabOrderStatus): string | null {
  const next = NEXT_STATUS[status];
  if (!next) return null;
  return next
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

/* ── Upload Results Dialog ─────────────────────────── */
function UploadResultsDialog({ labId }: { labId: number }) {
  const [open, setOpen] = useState(false);
  const queryClient = useQueryClient();

  const uploadMutation = useMutation({
    mutationFn: (data: { result: Record<string, unknown>; critical_flag?: boolean }) =>
      uploadLabResults(labId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.labs.all });
      toast.success("Results uploaded successfully");
      setOpen(false);
    },
    onError: () => {
      toast.error("Failed to upload results");
    },
  });

  function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    let resultData: Record<string, unknown>;
    try {
      resultData = JSON.parse(fd.get("result") as string);
    } catch {
      toast.error("Results must be valid JSON");
      return;
    }
    uploadMutation.mutate({ result: resultData });
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button size="sm" variant="outline">
          Upload Results
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Upload Lab Results</DialogTitle>
          <DialogDescription>
            Enter the result data as JSON for lab order #{labId}.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor={`result-${labId}`}>
              Result Data <span className="text-xs text-muted-foreground">(JSON)</span>
            </Label>
            <Textarea
              id={`result-${labId}`}
              name="result"
              rows={6}
              required
              placeholder='{"hemoglobin": "14.2 g/dL", "wbc": "7500 /uL"}'
              className="font-mono text-sm"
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
            <Button type="submit" disabled={uploadMutation.isPending}>
              {uploadMutation.isPending ? "Uploading..." : "Upload Results"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

/* ── Status Transition Button ──────────────────────── */
function StatusTransitionButton({
  labId,
  currentStatus,
}: {
  labId: number;
  currentStatus: LabOrderStatus;
}) {
  const queryClient = useQueryClient();
  const label = nextStatusLabel(currentStatus);
  const nextStatus = NEXT_STATUS[currentStatus];

  const mutation = useMutation({
    mutationFn: (status: string) => updateLabStatus(labId, status),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.labs.all });
      toast.success("Status updated");
    },
    onError: () => {
      toast.error("Failed to update status");
    },
  });

  if (!label || !nextStatus) return null;

  return (
    <Button
      size="sm"
      variant="secondary"
      disabled={mutation.isPending}
      onClick={() => mutation.mutate(nextStatus)}
    >
      {mutation.isPending ? "Updating..." : label}
    </Button>
  );
}

/* ── Main Page ──────────────────────────────────────── */
export default function AdminLabOrdersPage() {
  const [statusFilter, setStatusFilter] = useState("all");
  const [page, setPage] = useState(1);

  const queryParams = {
    status: statusFilter === "all" ? undefined : statusFilter,
    page,
    per_page: 20,
  };

  const { data, isLoading } = useQuery({
    queryKey: queryKeys.labs.list(queryParams),
    queryFn: () => getLabOrders(queryParams),
  });

  const labs = data?.items ?? [];
  const totalPages = data?.pages ?? 1;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Lab Orders"
        description="Manage laboratory test orders and track results"
      />

      {/* Filter */}
      <Card>
        <CardContent className="flex items-center gap-4 pt-6">
          <Label className="text-sm font-medium">Status</Label>
          <Select
            value={statusFilter}
            onValueChange={(val) => {
              setStatusFilter(val);
              setPage(1);
            }}
          >
            <SelectTrigger className="w-48">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {STATUS_OPTIONS.map((s) => (
                <SelectItem key={s} value={s}>
                  {s === "all"
                    ? "All"
                    : s
                        .replace(/_/g, " ")
                        .replace(/\b\w/g, (c) => c.toUpperCase())}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </CardContent>
      </Card>

      {/* Table */}
      <Card>
        <CardContent className="p-0">
          {isLoading ? (
            <div className="space-y-3 p-6">
              {Array.from({ length: 5 }).map((_, i) => (
                <Skeleton key={i} className="h-10 w-full" />
              ))}
            </div>
          ) : labs.length === 0 ? (
            <EmptyState
              icon={FlaskConical}
              title="No lab orders found"
              description="No lab orders match the current filter"
            />
          ) : (
            <>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Test Name</TableHead>
                    <TableHead>Patient ID</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Ordered</TableHead>
                    <TableHead>Completed</TableHead>
                    <TableHead>Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {labs.map((lab) => (
                    <TableRow key={lab.id}>
                      <TableCell className="font-medium">
                        {lab.test_name}
                      </TableCell>
                      <TableCell>{lab.patient_id}</TableCell>
                      <TableCell>
                        <StatusBadge status={lab.status} />
                      </TableCell>
                      <TableCell>{formatDate(lab.ordered_at)}</TableCell>
                      <TableCell>
                        {formatDate(lab.completed_at)}
                      </TableCell>
                      <TableCell>
                        <div className="flex items-center gap-2">
                          <StatusTransitionButton
                            labId={lab.id}
                            currentStatus={lab.status}
                          />
                          {(lab.status === "processing" ||
                            lab.status === "completed") && (
                            <UploadResultsDialog labId={lab.id} />
                          )}
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>

              {/* Pagination */}
              {totalPages > 1 && (
                <div className="flex items-center justify-between border-t px-6 py-4">
                  <p className="text-sm text-muted-foreground">
                    Page {page} of {totalPages} ({data?.total ?? 0} records)
                  </p>
                  <div className="flex gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={page <= 1}
                      onClick={() => setPage((p) => p - 1)}
                    >
                      Previous
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={page >= totalPages}
                      onClick={() => setPage((p) => p + 1)}
                    >
                      Next
                    </Button>
                  </div>
                </div>
              )}
            </>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
