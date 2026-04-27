"use client";

import { Stethoscope } from "lucide-react";

import { Card, CardContent } from "@/components/ui/card";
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
import { useDoctors } from "@/lib/hooks/use-doctors";
import { formatCurrency } from "@/lib/utils/format";

export default function AdminDoctorsPage() {
  const { data, isLoading } = useDoctors();
  const doctors = data?.items ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Doctor Management"
        description="Manage doctor profiles, specializations, and assignments"
      />

      <Card>
        <CardContent className="p-0">
          {isLoading ? (
            <div className="space-y-3 p-6">
              {Array.from({ length: 5 }).map((_, i) => (
                <Skeleton key={i} className="h-10 w-full" />
              ))}
            </div>
          ) : doctors.length === 0 ? (
            <EmptyState
              icon={Stethoscope}
              title="No doctors found"
              description="No doctor profiles have been created yet"
            />
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Name</TableHead>
                  <TableHead>Email</TableHead>
                  <TableHead>Specialization</TableHead>
                  <TableHead>Department</TableHead>
                  <TableHead>Fee</TableHead>
                  <TableHead>Status</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {doctors.map((doc) => (
                  <TableRow key={doc.id}>
                    <TableCell className="font-medium">
                      {doc.user_name}
                    </TableCell>
                    <TableCell>{doc.user_email}</TableCell>
                    <TableCell>{doc.specialization ?? "---"}</TableCell>
                    <TableCell>{doc.department ?? "---"}</TableCell>
                    <TableCell>{formatCurrency(doc.consultation_fee)}</TableCell>
                    <TableCell>
                      <StatusBadge
                        status={doc.is_available ? "available" : "maintenance"}
                      />
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
