"use client";

import {
  Users,
  Stethoscope,
  CalendarDays,
  BedDouble,
  IndianRupee,
  Receipt,
  ClipboardList,
  TrendingUp,
} from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { PageHeader } from "@/components/shared/page-header";
import { useDashboardKPIs } from "@/lib/hooks/use-admin";
import { formatCurrency } from "@/lib/utils/format";

export default function AdminDashboard() {
  const { data: kpis, isLoading } = useDashboardKPIs();

  const bedOccupancyPct =
    kpis && kpis.beds_total > 0
      ? Math.round((kpis.beds_occupied / kpis.beds_total) * 100)
      : 0;

  const primaryCards = [
    {
      title: "Total Patients",
      icon: Users,
      value: kpis?.total_patients ?? 0,
      color: "text-primary",
    },
    {
      title: "Total Doctors",
      icon: Stethoscope,
      value: kpis?.total_doctors ?? 0,
      color: "text-info",
    },
    {
      title: "Appointments Today",
      icon: CalendarDays,
      value: kpis?.appointments_today ?? 0,
      color: "text-warning",
    },
    {
      title: "Revenue This Month",
      icon: IndianRupee,
      value: kpis ? formatCurrency(kpis.revenue_this_month) : formatCurrency(0),
      color: "text-success",
    },
  ];

  const secondaryCards = [
    {
      title: "Consultations Today",
      icon: ClipboardList,
      value: kpis?.consultations_today ?? 0,
      color: "text-success",
    },
    {
      title: "Bed Occupancy",
      icon: BedDouble,
      value: kpis
        ? `${kpis.beds_occupied}/${kpis.beds_total} (${bedOccupancyPct}%)`
        : "0/0 (0%)",
      color: "text-primary",
    },
    {
      title: "Beds Available",
      icon: TrendingUp,
      value: kpis?.beds_available ?? 0,
      color: "text-info",
    },
    {
      title: "Pending Invoices",
      icon: Receipt,
      value: kpis?.pending_invoices ?? 0,
      color: "text-destructive",
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Admin Dashboard"
        description="Hospital performance overview and key metrics"
      />

      {/* Primary KPI cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {primaryCards.map((card) => (
          <Card key={card.title} className="transition-shadow hover:shadow-md">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                {card.title}
              </CardTitle>
              <card.icon className={`h-5 w-5 ${card.color}`} />
            </CardHeader>
            <CardContent>
              {isLoading ? (
                <Skeleton className="h-8 w-24" />
              ) : (
                <div className="text-2xl font-bold">{card.value}</div>
              )}
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Secondary KPI cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {secondaryCards.map((card) => (
          <Card key={card.title} className="transition-shadow hover:shadow-md">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                {card.title}
              </CardTitle>
              <card.icon className={`h-4 w-4 ${card.color}`} />
            </CardHeader>
            <CardContent>
              {isLoading ? (
                <Skeleton className="h-7 w-20" />
              ) : (
                <div className="text-xl font-semibold">{card.value}</div>
              )}
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
