"use client";

import { useState } from "react";
import {
  useQuery,
  useMutation,
  useQueryClient,
} from "@tanstack/react-query";
import { Plus, Receipt } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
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
  getInvoices,
  createInvoice,
  recordPayment,
} from "@/lib/api/billing";
import { formatCurrency, formatDate } from "@/lib/utils/format";
import { queryKeys } from "@/lib/constants/query-keys";

const STATUS_OPTIONS = ["all", "pending", "partial", "paid", "cancelled"] as const;
const PAYMENT_METHODS = ["cash", "upi", "card"] as const;

/* ── Record Payment Dialog ─────────────────────────── */
function RecordPaymentDialog({ invoiceId }: { invoiceId: number }) {
  const [open, setOpen] = useState(false);
  const queryClient = useQueryClient();

  const payMutation = useMutation({
    mutationFn: (data: { amount: number; payment_method: string }) =>
      recordPayment(invoiceId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.billing.all });
      toast.success("Payment recorded successfully");
      setOpen(false);
    },
    onError: () => {
      toast.error("Failed to record payment");
    },
  });

  function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    payMutation.mutate({
      amount: Number(fd.get("amount")),
      payment_method: fd.get("payment_method") as string,
    });
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button size="sm" variant="outline">
          Record Payment
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Record Payment</DialogTitle>
          <DialogDescription>
            Enter the payment amount and method for invoice #{invoiceId}.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor={`amount-${invoiceId}`}>Amount</Label>
            <Input
              id={`amount-${invoiceId}`}
              name="amount"
              type="number"
              step="0.01"
              min={1}
              required
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor={`method-${invoiceId}`}>Payment Method</Label>
            <Select name="payment_method" required>
              <SelectTrigger>
                <SelectValue placeholder="Select method" />
              </SelectTrigger>
              <SelectContent>
                {PAYMENT_METHODS.map((m) => (
                  <SelectItem key={m} value={m}>
                    {m.toUpperCase()}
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
            <Button type="submit" disabled={payMutation.isPending}>
              {payMutation.isPending ? "Recording..." : "Record Payment"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

/* ── Create Invoice Dialog ─────────────────────────── */
function CreateInvoiceDialog() {
  const [open, setOpen] = useState(false);
  const queryClient = useQueryClient();

  const createMutation = useMutation({
    mutationFn: createInvoice,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.billing.all });
      toast.success("Invoice created successfully");
      setOpen(false);
    },
    onError: () => {
      toast.error("Failed to create invoice");
    },
  });

  function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    let lineItems: Record<string, unknown>[] = [];
    try {
      lineItems = JSON.parse(fd.get("line_items") as string);
    } catch {
      toast.error("Line items must be valid JSON");
      return;
    }
    createMutation.mutate({
      patient_id: Number(fd.get("patient_id")),
      line_items: lineItems,
      subtotal: Number(fd.get("subtotal")),
      total: Number(fd.get("total")),
    });
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button>
          <Plus className="mr-2 h-4 w-4" />
          Create Invoice
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Create Invoice</DialogTitle>
          <DialogDescription>
            Create a new invoice for a patient.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="patient_id">Patient ID</Label>
            <Input
              id="patient_id"
              name="patient_id"
              type="number"
              min={1}
              required
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="line_items">
              Line Items <span className="text-xs text-muted-foreground">(JSON array)</span>
            </Label>
            <Textarea
              id="line_items"
              name="line_items"
              rows={4}
              required
              placeholder='[{"description": "Consultation", "amount": 500}]'
              className="font-mono text-sm"
            />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="subtotal">Subtotal</Label>
              <Input
                id="subtotal"
                name="subtotal"
                type="number"
                step="0.01"
                min={0}
                required
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="total">Total</Label>
              <Input
                id="total"
                name="total"
                type="number"
                step="0.01"
                min={0}
                required
              />
            </div>
          </div>
          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={() => setOpen(false)}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={createMutation.isPending}>
              {createMutation.isPending ? "Creating..." : "Create Invoice"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

/* ── Main Page ──────────────────────────────────────── */
export default function AdminBillingPage() {
  const [statusFilter, setStatusFilter] = useState("all");
  const [page, setPage] = useState(1);

  const queryParams = {
    status: statusFilter === "all" ? undefined : statusFilter,
    page,
    per_page: 20,
  };

  const { data, isLoading } = useQuery({
    queryKey: queryKeys.billing.list(queryParams),
    queryFn: () => getInvoices(queryParams),
  });

  const invoices = data?.items ?? [];
  const totalPages = data?.pages ?? 1;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Invoice Management"
        description="Create, view, and manage patient invoices"
      >
        <CreateInvoiceDialog />
      </PageHeader>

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
            <SelectTrigger className="w-40">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {STATUS_OPTIONS.map((s) => (
                <SelectItem key={s} value={s}>
                  {s === "all" ? "All" : s.charAt(0).toUpperCase() + s.slice(1)}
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
          ) : invoices.length === 0 ? (
            <EmptyState
              icon={Receipt}
              title="No invoices found"
              description="No invoices match the current filter"
            />
          ) : (
            <>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Invoice #</TableHead>
                    <TableHead>Patient ID</TableHead>
                    <TableHead className="text-right">Total</TableHead>
                    <TableHead className="text-right">Paid</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Date</TableHead>
                    <TableHead>Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {invoices.map((inv) => (
                    <TableRow key={inv.id}>
                      <TableCell className="font-mono text-sm">
                        {inv.invoice_number}
                      </TableCell>
                      <TableCell>{inv.patient_id}</TableCell>
                      <TableCell className="text-right">
                        {formatCurrency(inv.total)}
                      </TableCell>
                      <TableCell className="text-right">
                        {formatCurrency(inv.paid_amount)}
                      </TableCell>
                      <TableCell>
                        <StatusBadge status={inv.status} />
                      </TableCell>
                      <TableCell>{formatDate(inv.created_at)}</TableCell>
                      <TableCell>
                        {(inv.status === "pending" ||
                          inv.status === "partial") && (
                          <RecordPaymentDialog invoiceId={inv.id} />
                        )}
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
