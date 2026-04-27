"use client";

import { useState, useEffect } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { PageHeader } from "@/components/shared/page-header";
import { getMyDoctorProfile, updateDoctor } from "@/lib/api/doctors";

export default function DoctorProfilePage() {
  const queryClient = useQueryClient();

  const { data: doctor, isLoading } = useQuery({
    queryKey: ["doctors", "me"],
    queryFn: getMyDoctorProfile,
  });

  const [consultationFee, setConsultationFee] = useState<number>(0);
  const [isAvailable, setIsAvailable] = useState(false);
  const [acceptingNewPatients, setAcceptingNewPatients] = useState(false);

  useEffect(() => {
    if (doctor) {
      setConsultationFee(doctor.consultation_fee);
      setIsAvailable(doctor.is_available);
      setAcceptingNewPatients(doctor.accepting_new_patients);
    }
  }, [doctor]);

  const updateMutation = useMutation({
    mutationFn: (data: { consultation_fee: number; is_available: boolean; accepting_new_patients: boolean }) =>
      updateDoctor(doctor!.id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["doctors", "me"] });
      toast.success("Profile updated successfully");
    },
    onError: () => {
      toast.error("Failed to update profile");
    },
  });

  function handleSave() {
    updateMutation.mutate({
      consultation_fee: consultationFee,
      is_available: isAvailable,
      accepting_new_patients: acceptingNewPatients,
    });
  }

  if (isLoading) {
    return (
      <div className="space-y-6">
        <PageHeader title="My Profile" />
        <Card>
          <CardContent className="space-y-4 pt-6">
            {Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className="h-10 w-full" />
            ))}
          </CardContent>
        </Card>
      </div>
    );
  }

  if (!doctor) return null;

  return (
    <div className="space-y-6">
      <PageHeader
        title="My Profile"
        description="View and update your doctor profile"
      />

      {/* Read-only info */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Professional Information</CardTitle>
        </CardHeader>
        <CardContent className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-1">
            <Label className="text-muted-foreground">Specialization</Label>
            <p className="text-sm font-medium">{doctor.specialization ?? "—"}</p>
          </div>
          <div className="space-y-1">
            <Label className="text-muted-foreground">Department</Label>
            <p className="text-sm font-medium">{doctor.department ?? "—"}</p>
          </div>
          <div className="space-y-1">
            <Label className="text-muted-foreground">Qualification</Label>
            <p className="text-sm font-medium">{doctor.qualification ?? "—"}</p>
          </div>
          <div className="space-y-1">
            <Label className="text-muted-foreground">License Number</Label>
            <p className="text-sm font-mono font-medium">{doctor.license_number ?? "—"}</p>
          </div>
        </CardContent>
      </Card>

      {/* Editable fields */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Settings</CardTitle>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="space-y-2">
            <Label htmlFor="consultation_fee">Consultation Fee</Label>
            <Input
              id="consultation_fee"
              type="number"
              min={0}
              value={consultationFee}
              onChange={(e) => setConsultationFee(Number(e.target.value))}
            />
          </div>

          <div className="flex items-center gap-3">
            <input
              id="is_available"
              type="checkbox"
              checked={isAvailable}
              onChange={(e) => setIsAvailable(e.target.checked)}
              className="h-4 w-4 rounded border-input"
            />
            <Label htmlFor="is_available">Available for appointments</Label>
          </div>

          <div className="flex items-center gap-3">
            <input
              id="accepting_new_patients"
              type="checkbox"
              checked={acceptingNewPatients}
              onChange={(e) => setAcceptingNewPatients(e.target.checked)}
              className="h-4 w-4 rounded border-input"
            />
            <Label htmlFor="accepting_new_patients">Accepting new patients</Label>
          </div>

          <Button
            onClick={handleSave}
            disabled={updateMutation.isPending}
          >
            {updateMutation.isPending ? "Saving..." : "Save Changes"}
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
