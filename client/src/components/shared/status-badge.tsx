import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

const statusStyles: Record<string, string> = {
  // Appointments
  scheduled: "bg-info/10 text-info border-info/20",
  checked_in: "bg-warning/10 text-warning border-warning/20",
  in_progress: "bg-primary/10 text-primary border-primary/20",
  completed: "bg-success/10 text-success border-success/20",
  cancelled: "bg-muted text-muted-foreground border-muted",
  no_show: "bg-destructive/10 text-destructive border-destructive/20",
  // Prescriptions
  active: "bg-primary/10 text-primary border-primary/20",
  dispensed: "bg-success/10 text-success border-success/20",
  // Lab orders
  ordered: "bg-info/10 text-info border-info/20",
  sample_collected: "bg-warning/10 text-warning border-warning/20",
  processing: "bg-primary/10 text-primary border-primary/20",
  // Invoices
  pending: "bg-warning/10 text-warning border-warning/20",
  partial: "bg-info/10 text-info border-info/20",
  paid: "bg-success/10 text-success border-success/20",
  // Beds
  available: "bg-success/10 text-success border-success/20",
  occupied: "bg-destructive/10 text-destructive border-destructive/20",
  maintenance: "bg-muted text-muted-foreground border-muted",
  reserved: "bg-warning/10 text-warning border-warning/20",
  // Admissions
  admitted: "bg-primary/10 text-primary border-primary/20",
  discharged: "bg-success/10 text-success border-success/20",
  transferred: "bg-info/10 text-info border-info/20",
};

function formatLabel(status: string): string {
  return status
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

export function StatusBadge({
  status,
  className,
}: {
  status: string;
  className?: string;
}) {
  return (
    <Badge
      variant="outline"
      className={cn(
        "text-xs font-medium",
        statusStyles[status] || "bg-muted text-muted-foreground",
        className
      )}
    >
      {formatLabel(status)}
    </Badge>
  );
}
