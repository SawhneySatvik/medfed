"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Separator } from "@/components/ui/separator";
import { PageHeader } from "@/components/shared/page-header";
import { useMyPatientProfile } from "@/lib/hooks/use-patients";
import { formatDate } from "@/lib/utils/format";

export default function PatientProfilePage() {
  const { data: profile, isLoading } = useMyPatientProfile();

  if (isLoading) {
    return (
      <div className="space-y-6">
        <PageHeader title="My Profile" />
        <Skeleton className="h-96 w-full" />
      </div>
    );
  }

  if (!profile) {
    return (
      <div className="space-y-6">
        <PageHeader title="My Profile" />
        <Card>
          <CardContent className="py-12 text-center text-muted-foreground">
            No patient profile linked to your account.
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader title="My Profile" description={`UHID: ${profile.uhid}`} />

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="font-heading text-lg">Personal Information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <InfoRow label="Full Name" value={`${profile.first_name} ${profile.last_name}`} />
            <InfoRow label="Date of Birth" value={formatDate(profile.date_of_birth)} />
            <InfoRow label="Gender" value={profile.gender || "—"} />
            <InfoRow label="Blood Group" value={profile.blood_group || "—"} />
            <Separator />
            <InfoRow label="Phone" value={profile.phone || "—"} />
            <InfoRow label="Email" value={profile.email || "—"} />
            <InfoRow label="Address" value={profile.address || "—"} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="font-heading text-lg">Medical Information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <p className="text-sm font-medium text-muted-foreground">Allergies</p>
              <div className="mt-1 flex flex-wrap gap-1.5">
                {profile.allergies && profile.allergies.length > 0 ? (
                  profile.allergies.map((a) => (
                    <Badge key={a} variant="outline" className="bg-destructive/5 text-destructive border-destructive/20">{a}</Badge>
                  ))
                ) : (
                  <span className="text-sm text-muted-foreground">None reported</span>
                )}
              </div>
            </div>
            <Separator />
            <InfoRow label="Emergency Contact" value={profile.emergency_contact_name || "—"} />
            <InfoRow label="Emergency Phone" value={profile.emergency_contact_phone || "—"} />
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

function InfoRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between text-sm">
      <span className="text-muted-foreground">{label}</span>
      <span className="font-medium">{value}</span>
    </div>
  );
}
