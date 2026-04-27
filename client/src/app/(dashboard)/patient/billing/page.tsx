"use client";

import { Receipt } from "lucide-react";

import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Skeleton } from "@/components/ui/skeleton";
import { PageHeader } from "@/components/shared/page-header";
import { StatusBadge } from "@/components/shared/status-badge";
import { EmptyState } from "@/components/shared/empty-state";
import { useMyPatientProfile } from "@/lib/hooks/use-patients";
import { usePatientInvoices } from "@/lib/hooks/use-billing";
import { formatDate, formatCurrency } from "@/lib/utils/format";

export default function PatientBillingPage() {
  const { data: profile } = useMyPatientProfile();
  const { data, isLoading } = usePatientInvoices(profile?.id || 0);

  return (
    <div className="space-y-6">
      <PageHeader title="Billing History" description="View your invoices and payment status" />

      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => <Skeleton key={i} className="h-16 w-full" />)}
        </div>
      ) : data?.items && data.items.length > 0 ? (
        <div className="rounded-lg border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Invoice</TableHead>
                <TableHead>Date</TableHead>
                <TableHead className="text-right">Total</TableHead>
                <TableHead className="text-right">Paid</TableHead>
                <TableHead>Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.items.map((inv) => (
                <TableRow key={inv.id}>
                  <TableCell className="font-mono text-xs font-medium">{inv.invoice_number}</TableCell>
                  <TableCell className="text-sm">{formatDate(inv.created_at)}</TableCell>
                  <TableCell className="text-right text-sm">{formatCurrency(inv.total)}</TableCell>
                  <TableCell className="text-right text-sm">{formatCurrency(inv.paid_amount)}</TableCell>
                  <TableCell><StatusBadge status={inv.status} /></TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      ) : (
        <EmptyState icon={Receipt} title="No invoices" description="Your billing history will appear here after consultations" />
      )}
    </div>
  );
}
