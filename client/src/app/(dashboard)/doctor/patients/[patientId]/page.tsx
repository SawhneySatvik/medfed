"use client";

import { useParams, useRouter } from "next/navigation";
import {
  ArrowLeft,
  ClipboardList,
  FlaskConical,
  Pill,
  User,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { PageHeader } from "@/components/shared/page-header";
import { StatusBadge } from "@/components/shared/status-badge";
import { EmptyState } from "@/components/shared/empty-state";
import { usePatient } from "@/lib/hooks/use-patients";
import { usePatientConsultations } from "@/lib/hooks/use-consultations";
import { usePatientPrescriptions } from "@/lib/hooks/use-prescriptions";
import { usePatientLabOrders } from "@/lib/hooks/use-labs";
import { formatDate } from "@/lib/utils/format";
import { TagManager } from "./_components/tag-manager";
import { RiskFlagsCard } from "./_components/risk-flags-card";

export default function DoctorPatientDetailPage() {
  const params = useParams();
  const router = useRouter();
  const patientId = Number(params.patientId);

  const { data: patient, isLoading: patientLoading } = usePatient(patientId);
  const { data: consultations, isLoading: consultationsLoading } =
    usePatientConsultations(patientId);
  const { data: prescriptions, isLoading: prescriptionsLoading } =
    usePatientPrescriptions(patientId);
  const { data: labOrders, isLoading: labsLoading } =
    usePatientLabOrders(patientId);

  if (patientLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-48 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  if (!patient) {
    return (
      <div className="space-y-6">
        <PageHeader title="Patient Not Found" />
        <Card>
          <CardContent className="py-12 text-center">
            <p className="text-muted-foreground">
              Could not find patient with ID #{patientId}.
            </p>
            <Button
              variant="outline"
              className="mt-4"
              onClick={() => router.push("/doctor/patients")}
            >
              <ArrowLeft className="mr-1.5 h-4 w-4" />
              Back to Patients
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title={`${patient.first_name} ${patient.last_name}`}
        description={`UHID: ${patient.uhid}`}
      >
        <Button
          variant="outline"
          size="sm"
          onClick={() => router.push("/doctor/patients")}
        >
          <ArrowLeft className="mr-1.5 h-4 w-4" />
          Back
        </Button>
      </PageHeader>

      {/* Patient Info Card */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <User className="h-4 w-4 text-primary" />
            <CardTitle className="font-heading text-lg">
              Patient Information
            </CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <InfoItem label="Name" value={`${patient.first_name} ${patient.last_name}`} />
            <InfoItem label="UHID" value={patient.uhid} />
            <InfoItem
              label="Date of Birth"
              value={patient.date_of_birth ? formatDate(patient.date_of_birth) : "---"}
            />
            <InfoItem
              label="Gender"
              value={patient.gender ? patient.gender.charAt(0).toUpperCase() + patient.gender.slice(1) : "---"}
            />
            <InfoItem label="Blood Group" value={patient.blood_group || "---"} />
            <InfoItem label="Phone" value={patient.phone || "---"} />
            <InfoItem label="Email" value={patient.email || "---"} />
            <InfoItem
              label="Emergency Contact"
              value={
                patient.emergency_contact_name
                  ? `${patient.emergency_contact_name} (${patient.emergency_contact_phone || "---"})`
                  : "---"
              }
            />
            <InfoItem
              label="Allergies"
              value={
                patient.allergies && patient.allergies.length > 0
                  ? patient.allergies.join(", ")
                  : "None reported"
              }
            />
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-6 md:grid-cols-2">
        <TagManager patientId={patientId} />
        <RiskFlagsCard patientId={patientId} />
      </div>

      {/* Tabs: Consultations, Prescriptions, Lab Results */}
      <Tabs defaultValue="consultations">
        <TabsList>
          <TabsTrigger value="consultations" className="gap-1.5">
            <ClipboardList className="h-3.5 w-3.5" />
            Consultations
          </TabsTrigger>
          <TabsTrigger value="prescriptions" className="gap-1.5">
            <Pill className="h-3.5 w-3.5" />
            Prescriptions
          </TabsTrigger>
          <TabsTrigger value="labs" className="gap-1.5">
            <FlaskConical className="h-3.5 w-3.5" />
            Lab Results
          </TabsTrigger>
        </TabsList>

        {/* Consultations Tab */}
        <TabsContent value="consultations">
          {consultationsLoading ? (
            <div className="space-y-3">
              {[1, 2, 3].map((i) => (
                <Skeleton key={i} className="h-24 w-full" />
              ))}
            </div>
          ) : consultations?.items && consultations.items.length > 0 ? (
            <div className="space-y-3">
              {consultations.items.map((c) => (
                <Card key={c.id}>
                  <CardContent className="p-4">
                    <div className="flex items-start justify-between">
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <p className="font-medium">
                            Consultation #{c.id}
                          </p>
                          <StatusBadge status={c.status} />
                        </div>
                        <p className="text-sm text-muted-foreground">
                          {formatDate(c.created_at)}
                        </p>
                        {c.diagnosis && (
                          <p className="text-sm">
                            <span className="font-medium">Diagnosis:</span>{" "}
                            {c.diagnosis}
                          </p>
                        )}
                        {c.assessment && (
                          <p className="text-sm text-muted-foreground line-clamp-2">
                            {c.assessment}
                          </p>
                        )}
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          ) : (
            <EmptyState
              icon={ClipboardList}
              title="No consultations"
              description="No consultations recorded for this patient."
            />
          )}
        </TabsContent>

        {/* Prescriptions Tab */}
        <TabsContent value="prescriptions">
          {prescriptionsLoading ? (
            <div className="space-y-3">
              {[1, 2, 3].map((i) => (
                <Skeleton key={i} className="h-24 w-full" />
              ))}
            </div>
          ) : prescriptions?.items && prescriptions.items.length > 0 ? (
            <div className="space-y-3">
              {prescriptions.items.map((rx) => (
                <Card key={rx.id}>
                  <CardContent className="p-4">
                    <div className="flex items-start justify-between">
                      <div className="space-y-1.5">
                        <div className="flex items-center gap-2">
                          <p className="font-medium">
                            Prescription #{rx.id}
                          </p>
                          <StatusBadge status={rx.status} />
                        </div>
                        <p className="text-sm text-muted-foreground">
                          {formatDate(rx.created_at)}
                        </p>
                        {rx.items && rx.items.length > 0 && (
                          <div className="mt-2 space-y-1">
                            {rx.items.map((item, idx) => (
                              <p key={idx} className="text-sm">
                                <span className="font-medium">
                                  {item.drug_name}
                                </span>
                                {item.dosage && ` - ${item.dosage}`}
                                {item.frequency && ` | ${item.frequency}`}
                                {item.duration && ` | ${item.duration}`}
                              </p>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          ) : (
            <EmptyState
              icon={Pill}
              title="No prescriptions"
              description="No prescriptions on file for this patient."
            />
          )}
        </TabsContent>

        {/* Lab Results Tab */}
        <TabsContent value="labs">
          {labsLoading ? (
            <div className="space-y-3">
              {[1, 2, 3].map((i) => (
                <Skeleton key={i} className="h-20 w-full" />
              ))}
            </div>
          ) : labOrders?.items && labOrders.items.length > 0 ? (
            <div className="space-y-3">
              {labOrders.items.map((lab) => (
                <Card key={lab.id}>
                  <CardContent className="p-4">
                    <div className="flex items-start justify-between">
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <p className="font-medium">{lab.test_name}</p>
                          <StatusBadge status={lab.status} />
                          {lab.critical_flag && (
                            <span className="rounded bg-destructive/10 px-1.5 py-0.5 text-xs font-semibold text-destructive">
                              CRITICAL
                            </span>
                          )}
                        </div>
                        <p className="text-sm text-muted-foreground">
                          Ordered: {formatDate(lab.ordered_at)}
                          {lab.completed_at &&
                            ` | Completed: ${formatDate(lab.completed_at)}`}
                        </p>
                        {lab.result && (
                          <pre className="mt-2 max-h-32 overflow-auto rounded bg-muted p-2 text-xs">
                            {JSON.stringify(lab.result, null, 2)}
                          </pre>
                        )}
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          ) : (
            <EmptyState
              icon={FlaskConical}
              title="No lab results"
              description="No lab orders found for this patient."
            />
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}

function InfoItem({ label, value }: { label: string; value: string }) {
  return (
    <div className="space-y-0.5">
      <p className="text-xs font-medium text-muted-foreground">{label}</p>
      <p className="text-sm font-medium">{value}</p>
    </div>
  );
}
