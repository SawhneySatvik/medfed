"use client";

import { useState } from "react";
import { format } from "date-fns";
import { CalendarDays, Clock, Loader2 } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useDoctors, useDoctorSlots } from "@/lib/hooks/use-doctors";
import { useBookAppointment } from "@/lib/hooks/use-appointments";
import type { Slot } from "@/lib/types";

interface BookAppointmentDialogProps {
  patientId: number;
  trigger?: React.ReactNode;
}

export function BookAppointmentDialog({
  patientId,
  trigger,
}: BookAppointmentDialogProps) {
  const [open, setOpen] = useState(false);
  const [step, setStep] = useState<1 | 2>(1);
  const [selectedDoctorId, setSelectedDoctorId] = useState<number | null>(null);
  const [selectedDate, setSelectedDate] = useState("");
  const [selectedSlot, setSelectedSlot] = useState<Slot | null>(null);
  const [reason, setReason] = useState("");

  const { data: doctorsData } = useDoctors({ per_page: 50 });
  const { data: slots, isLoading: slotsLoading } = useDoctorSlots(
    selectedDoctorId || 0,
    selectedDate
  );
  const bookMutation = useBookAppointment();

  function reset() {
    setStep(1);
    setSelectedDoctorId(null);
    setSelectedDate("");
    setSelectedSlot(null);
    setReason("");
  }

  async function handleBook() {
    if (!selectedDoctorId || !selectedDate || !selectedSlot) return;

    try {
      await bookMutation.mutateAsync({
        patient_id: patientId,
        doctor_id: selectedDoctorId,
        scheduled_date: selectedDate,
        slot_start: selectedSlot.start,
        slot_end: selectedSlot.end,
        reason: reason || undefined,
      });
      toast.success("Appointment booked successfully!");
      setOpen(false);
      reset();
    } catch {
      toast.error("Failed to book appointment. The slot may already be taken.");
    }
  }

  return (
    <Dialog
      open={open}
      onOpenChange={(val) => {
        setOpen(val);
        if (!val) reset();
      }}
    >
      <DialogTrigger asChild>
        {trigger || (
          <Button>
            <CalendarDays className="mr-2 h-4 w-4" />
            Book Appointment
          </Button>
        )}
      </DialogTrigger>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle className="font-heading">Book Appointment</DialogTitle>
          <DialogDescription>
            {step === 1
              ? "Select a doctor and date"
              : "Choose a time slot"}
          </DialogDescription>
        </DialogHeader>

        {step === 1 && (
          <div className="space-y-4 pt-2">
            <div className="space-y-2">
              <Label>Doctor</Label>
              <Select
                onValueChange={(val) => setSelectedDoctorId(Number(val))}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Select a doctor" />
                </SelectTrigger>
                <SelectContent>
                  {doctorsData?.items?.map((doc) => (
                    <SelectItem key={doc.id} value={String(doc.id)}>
                      Dr. {doc.user_name} — {doc.specialization || "General"}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label>Date</Label>
              <Input
                type="date"
                value={selectedDate}
                min={format(new Date(), "yyyy-MM-dd")}
                onChange={(e) => setSelectedDate(e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label>Reason (optional)</Label>
              <Input
                placeholder="Brief reason for visit"
                value={reason}
                onChange={(e) => setReason(e.target.value)}
              />
            </div>

            <Button
              className="w-full"
              disabled={!selectedDoctorId || !selectedDate}
              onClick={() => setStep(2)}
            >
              View Available Slots
            </Button>
          </div>
        )}

        {step === 2 && (
          <div className="space-y-4 pt-2">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                setStep(1);
                setSelectedSlot(null);
              }}
            >
              &larr; Back
            </Button>

            {slotsLoading ? (
              <div className="flex items-center justify-center py-8">
                <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
              </div>
            ) : slots && slots.length > 0 ? (
              <div className="grid grid-cols-3 gap-2">
                {slots.map((slot) => (
                  <Button
                    key={slot.start}
                    variant={
                      selectedSlot?.start === slot.start ? "default" : "outline"
                    }
                    size="sm"
                    className="text-xs"
                    onClick={() => setSelectedSlot(slot)}
                  >
                    <Clock className="mr-1 h-3 w-3" />
                    {slot.start}
                  </Button>
                ))}
              </div>
            ) : (
              <p className="py-8 text-center text-sm text-muted-foreground">
                No slots available for this date. Try another day.
              </p>
            )}

            {selectedSlot && (
              <div className="rounded-md bg-primary/5 p-3 text-sm">
                <span className="font-medium">Selected:</span>{" "}
                {selectedDate} at {selectedSlot.start} - {selectedSlot.end}
              </div>
            )}

            <Button
              className="w-full"
              disabled={!selectedSlot || bookMutation.isPending}
              onClick={handleBook}
            >
              {bookMutation.isPending && (
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              )}
              Confirm Booking
            </Button>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}
