"use client";

import {
  Building2,
  Users,
  Stethoscope,
  UserCog,
  IndianRupee,
} from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { PageHeader } from "@/components/shared/page-header";
import { useSuperAdminDashboard } from "@/lib/hooks/use-superadmin";
import { formatCurrency } from "@/lib/utils/format";

export default function SuperAdminDashboard() {
  const { data: dashboard, isLoading } = useSuperAdminDashboard();

  const cards = [
    {
      title: "Total Hospitals",
      icon: Building2,
      value: dashboard?.total_hospitals ?? 0,
      color: "text-primary",
    },
    {
      title: "Total Patients",
      icon: Users,
      value: dashboard?.total_patients ?? 0,
      color: "text-info",
    },
    {
      title: "Total Doctors",
      icon: Stethoscope,
      value: dashboard?.total_doctors ?? 0,
      color: "text-warning",
    },
    {
      title: "Total Users",
      icon: UserCog,
      value: dashboard?.total_users ?? 0,
      color: "text-success",
    },
    {
      title: "Total Revenue",
      icon: IndianRupee,
      value: dashboard ? formatCurrency(dashboard.total_revenue) : formatCurrency(0),
      color: "text-destructive",
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Super Admin Dashboard"
        description="Platform-wide overview and key metrics"
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
        {cards.map((card) => (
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
    </div>
  );
}
