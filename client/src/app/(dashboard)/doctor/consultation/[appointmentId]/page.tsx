"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import {
  ArrowLeft,
  CheckCircle2,
  FlaskConical,
  Loader2,
  Pill,
  Plus,
  Save,
  Trash2,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
import { PageHeader } from "@/components/shared/page-header";
import { StatusBadge } from "@/components/shared/status-badge";
import {
  useCreateConsultation,
  useUpdateConsultation,
  useCompleteConsultation,
} from "@/lib/hooks/use-consultations";
import { getConsultation } from "@/lib/api/consultations";
import { createPrescription } from "@/lib/api/prescriptions";
import { createLabOrder } from "@/lib/api/labs";
import type { Consultation, PrescriptionItem, LabOrder } from "@/lib/types";

// Phase 3.5 — clinical AI components
import { SoapSummaryButton } from "./_components/soap-summary-button";
import { IcdSuggestButton } from "./_components/icd-suggest-button";
import { DischargeSummaryButton } from "./_components/discharge-summary-button";
import { DrugInteractionPanel } from "./_components/drug-interaction-panel";
import { toast } from "sonner";

interface VitalsState {
  bp_systolic: string;
  bp_diastolic: string;
  pulse: string;
  temperature: string;
  spo2: string;
  weight_kg: string;
}

interface DrugRow {
  drug_name: string;
  dosage: string;
  frequency: string;
  duration: string;
}

const emptyDrug: DrugRow = {
  drug_name: "",
  dosage: "",
  frequency: "",
  duration: "",
};

const emptyVitals: VitalsState = {
  bp_systolic: "",
  bp_diastolic: "",
  pulse: "",
  temperature: "",
  spo2: "",
  weight_kg: "",
};

export default function ConsultationWorkspace() {
  const params = useParams();
  const router = useRouter();
  const appointmentId = Number(params.appointmentId);

  // Core consultation state
  const [consultation, setConsultation] = useState<Consultation | null>(null);
  const [initializing, setInitializing] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // SOAP fields
  const [subjective, setSubjective] = useState("");
  const [objective, setObjective] = useState("");
  const [assessment, setAssessment] = useState("");
  const [plan, setPlan] = useState("");

  // Vitals
  const [vitals, setVitals] = useState<VitalsState>(emptyVitals);

  // Diagnosis
  const [diagnosis, setDiagnosis] = useState("");

  // Prescription writer
  const [drugs, setDrugs] = useState<DrugRow[]>([{ ...emptyDrug }]);
  const [savingRx, setSavingRx] = useState(false);
  const [rxSaved, setRxSaved] = useState(false);

  // Lab orders
  const [testName, setTestName] = useState("");
  const [orderedTests, setOrderedTests] = useState<LabOrder[]>([]);
  const [orderingLab, setOrderingLab] = useState(false);

  // Mutations
  const createMutation = useCreateConsultation();
  const updateMutation = useUpdateConsultation();
  const completeMutation = useCompleteConsultation();

  // Debounce ref
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // ---- Initialize consultation on mount ----
  useEffect(() => {
    if (!appointmentId) return;

    async function init() {
      try {
        const c = await createMutation.mutateAsync({
          appointment_id: appointmentId,
        });
        setConsultation(c);
        hydrateFromConsultation(c);
      } catch (err: unknown) {
        // 409 = consultation already exists, fetch it
        const axiosErr = err as { response?: { status?: number } };
        if (axiosErr?.response?.status === 409) {
          try {
            // The 409 response might contain the consultation ID.
            // Try fetching all consultations by iterating. A more robust
            // approach would be a dedicated API endpoint. For now we try
            // to get the consultation from the error response or re-fetch.
            const errData = err as {
              response?: { data?: { consultation_id?: number } };
            };
            const existingId = errData?.response?.data?.consultation_id;
            if (existingId) {
              const c = await getConsultation(existingId);
              setConsultation(c);
              hydrateFromConsultation(c);
            } else {
              setError(
                "A consultation already exists for this appointment. Could not retrieve its ID."
              );
            }
          } catch {
            setError("Failed to fetch existing consultation.");
          }
        } else {
          setError("Failed to create consultation. Please try again.");
        }
      } finally {
        setInitializing(false);
      }
    }

    init();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [appointmentId]);

  function hydrateFromConsultation(c: Consultation) {
    setSubjective(c.subjective || "");
    setObjective(c.objective || "");
    setAssessment(c.assessment || "");
    setPlan(c.plan || "");
    setDiagnosis(c.diagnosis || "");
    if (c.vitals && typeof c.vitals === "object") {
      const v = c.vitals as Record<string, unknown>;
      setVitals({
        bp_systolic: String(v.bp_systolic || ""),
        bp_diastolic: String(v.bp_diastolic || ""),
        pulse: String(v.pulse || ""),
        temperature: String(v.temperature || ""),
        spo2: String(v.spo2 || ""),
        weight_kg: String(v.weight_kg || ""),
      });
    }
  }

  // ---- Auto-save debounced ----
  const debouncedSave = useCallback(
    (fields: {
      subjective: string;
      objective: string;
      assessment: string;
      plan: string;
      diagnosis: string;
      vitals: VitalsState;
    }) => {
      if (!consultation) return;

      if (debounceRef.current) clearTimeout(debounceRef.current);

      debounceRef.current = setTimeout(() => {
        const vitalsPayload: Record<string, unknown> = {};
        if (fields.vitals.bp_systolic)
          vitalsPayload.bp_systolic = Number(fields.vitals.bp_systolic);
        if (fields.vitals.bp_diastolic)
          vitalsPayload.bp_diastolic = Number(fields.vitals.bp_diastolic);
        if (fields.vitals.pulse)
          vitalsPayload.pulse = Number(fields.vitals.pulse);
        if (fields.vitals.temperature)
          vitalsPayload.temperature = Number(fields.vitals.temperature);
        if (fields.vitals.spo2)
          vitalsPayload.spo2 = Number(fields.vitals.spo2);
        if (fields.vitals.weight_kg)
          vitalsPayload.weight_kg = Number(fields.vitals.weight_kg);

        updateMutation.mutate({
          id: consultation.id,
          data: {
            subjective: fields.subjective || null,
            objective: fields.objective || null,
            assessment: fields.assessment || null,
            plan: fields.plan || null,
            diagnosis: fields.diagnosis || null,
            vitals: vitalsPayload,
          },
        });
      }, 500);
    },
    [consultation, updateMutation]
  );

  // Trigger auto-save when SOAP/vitals/diagnosis change
  useEffect(() => {
    if (!consultation || consultation.status === "completed") return;
    debouncedSave({ subjective, objective, assessment, plan, diagnosis, vitals });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [subjective, objective, assessment, plan, diagnosis, vitals]);

  // Cleanup debounce on unmount
  useEffect(() => {
    return () => {
      if (debounceRef.current) clearTimeout(debounceRef.current);
    };
  }, []);

  // ---- Handlers ----
  function handleVitalChange(field: keyof VitalsState, value: string) {
    setVitals((prev) => ({ ...prev, [field]: value }));
  }

  function handleAddDrug() {
    setDrugs((prev) => [...prev, { ...emptyDrug }]);
  }

  function handleRemoveDrug(index: number) {
    setDrugs((prev) => prev.filter((_, i) => i !== index));
  }

  function handleDrugChange(
    index: number,
    field: keyof DrugRow,
    value: string
  ) {
    setDrugs((prev) => {
      const next = [...prev];
      next[index] = { ...next[index], [field]: value };
      return next;
    });
  }

  async function handleSavePrescription() {
    if (!consultation) return;
    const validDrugs = drugs.filter((d) => d.drug_name.trim());
    if (validDrugs.length === 0) return;

    setSavingRx(true);
    try {
      const items: Partial<PrescriptionItem>[] = validDrugs.map((d) => ({
        drug_name: d.drug_name,
        dosage: d.dosage || null,
        frequency: d.frequency || null,
        duration: d.duration || null,
      }));
      await createPrescription({
        consultation_id: consultation.id,
        items,
      });
      setRxSaved(true);
      // Reset after successful save
      setDrugs([{ ...emptyDrug }]);
      setTimeout(() => setRxSaved(false), 3000);
    } catch {
      // Prescription save failed silently for now
    } finally {
      setSavingRx(false);
    }
  }

  async function handleOrderLab() {
    if (!consultation || !testName.trim()) return;

    setOrderingLab(true);
    try {
      const order = await createLabOrder({
        consultation_id: consultation.id,
        test_name: testName.trim(),
      });
      setOrderedTests((prev) => [...prev, order]);
      setTestName("");
    } catch {
      // Lab order failed silently for now
    } finally {
      setOrderingLab(false);
    }
  }

  async function handleComplete() {
    if (!consultation) return;
    try {
      await completeMutation.mutateAsync(consultation.id);
      router.push("/doctor");
    } catch {
      // Complete failed
    }
  }

  const isCompleted = consultation?.status === "completed";

  // ---- Loading & Error states ----
  if (initializing) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-10 w-64" />
        <div className="grid gap-6 lg:grid-cols-5">
          <div className="space-y-4 lg:col-span-3">
            <Skeleton className="h-64 w-full" />
            <Skeleton className="h-48 w-full" />
          </div>
          <div className="space-y-4 lg:col-span-2">
            <Skeleton className="h-64 w-full" />
            <Skeleton className="h-48 w-full" />
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="space-y-6">
        <PageHeader title="Consultation" />
        <Card>
          <CardContent className="py-12 text-center">
            <p className="text-destructive">{error}</p>
            <Button
              variant="outline"
              className="mt-4"
              onClick={() => router.push("/doctor")}
            >
              <ArrowLeft className="mr-1.5 h-4 w-4" />
              Back to Dashboard
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Consultation #${consultation?.id || ""}`}
        description={`Appointment #${appointmentId} | Patient #${consultation?.patient_id || ""}`}
      >
        <div className="flex items-center gap-2">
          {consultation && <StatusBadge status={consultation.status} />}
          <Button variant="outline" size="sm" onClick={() => router.push("/doctor")}>
            <ArrowLeft className="mr-1.5 h-4 w-4" />
            Back
          </Button>
        </div>
      </PageHeader>

      <div className="grid gap-6 lg:grid-cols-5">
        {/* ============ LEFT COLUMN (3/5) ============ */}
        <div className="space-y-6 lg:col-span-3">
          {/* SOAP Tabs */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0">
              <CardTitle className="font-heading text-lg">
                SOAP Notes
              </CardTitle>
              <SoapSummaryButton consultationId={consultation?.id ?? null} />
            </CardHeader>
            <CardContent>
              <Tabs defaultValue="subjective">
                <TabsList className="w-full grid grid-cols-4">
                  <TabsTrigger value="subjective">Subjective</TabsTrigger>
                  <TabsTrigger value="objective">Objective</TabsTrigger>
                  <TabsTrigger value="assessment">Assessment</TabsTrigger>
                  <TabsTrigger value="plan">Plan</TabsTrigger>
                </TabsList>
                <TabsContent value="subjective">
                  <Textarea
                    placeholder="Chief complaint, history of present illness, review of systems..."
                    rows={6}
                    value={subjective}
                    onChange={(e) => setSubjective(e.target.value)}
                    disabled={isCompleted}
                  />
                </TabsContent>
                <TabsContent value="objective">
                  <Textarea
                    placeholder="Physical examination findings, observations..."
                    rows={6}
                    value={objective}
                    onChange={(e) => setObjective(e.target.value)}
                    disabled={isCompleted}
                  />
                </TabsContent>
                <TabsContent value="assessment">
                  <Textarea
                    placeholder="Clinical assessment, differential diagnosis..."
                    rows={6}
                    value={assessment}
                    onChange={(e) => setAssessment(e.target.value)}
                    disabled={isCompleted}
                  />
                </TabsContent>
                <TabsContent value="plan">
                  <Textarea
                    placeholder="Treatment plan, follow-up instructions..."
                    rows={6}
                    value={plan}
                    onChange={(e) => setPlan(e.target.value)}
                    disabled={isCompleted}
                  />
                </TabsContent>
              </Tabs>

              {updateMutation.isPending && (
                <p className="mt-2 flex items-center gap-1.5 text-xs text-muted-foreground">
                  <Loader2 className="h-3 w-3 animate-spin" />
                  Saving...
                </p>
              )}
            </CardContent>
          </Card>

          {/* Vitals */}
          <Card>
            <CardHeader>
              <CardTitle className="font-heading text-lg">Vitals</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid gap-4 sm:grid-cols-3">
                <VitalInput
                  label="BP Systolic (mmHg)"
                  value={vitals.bp_systolic}
                  onChange={(v) => handleVitalChange("bp_systolic", v)}
                  disabled={isCompleted}
                />
                <VitalInput
                  label="BP Diastolic (mmHg)"
                  value={vitals.bp_diastolic}
                  onChange={(v) => handleVitalChange("bp_diastolic", v)}
                  disabled={isCompleted}
                />
                <VitalInput
                  label="Pulse (bpm)"
                  value={vitals.pulse}
                  onChange={(v) => handleVitalChange("pulse", v)}
                  disabled={isCompleted}
                />
                <VitalInput
                  label="Temperature (F)"
                  value={vitals.temperature}
                  onChange={(v) => handleVitalChange("temperature", v)}
                  disabled={isCompleted}
                  step="0.1"
                />
                <VitalInput
                  label="SpO2 (%)"
                  value={vitals.spo2}
                  onChange={(v) => handleVitalChange("spo2", v)}
                  disabled={isCompleted}
                />
                <VitalInput
                  label="Weight (kg)"
                  value={vitals.weight_kg}
                  onChange={(v) => handleVitalChange("weight_kg", v)}
                  disabled={isCompleted}
                  step="0.1"
                />
              </div>
            </CardContent>
          </Card>

          {/* Diagnosis */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0">
              <CardTitle className="font-heading text-lg">Diagnosis</CardTitle>
              <IcdSuggestButton
                diagnosisText={diagnosis}
                onApply={(code, description) => {
                  // MVP: copy the chosen code to clipboard so the doctor can
                  // paste it. A future polish swaps this for an editable
                  // ICD-10 list with autosave.
                  if (typeof navigator !== "undefined" && navigator.clipboard) {
                    navigator.clipboard.writeText(`${code} — ${description}`);
                  }
                  toast.success(`Copied ${code} to clipboard`);
                }}
              />
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="space-y-1.5">
                <Label htmlFor="diagnosis">Diagnosis</Label>
                <Input
                  id="diagnosis"
                  placeholder="Primary diagnosis..."
                  value={diagnosis}
                  onChange={(e) => setDiagnosis(e.target.value)}
                  disabled={isCompleted}
                />
              </div>
              {consultation?.icd10_codes &&
                consultation.icd10_codes.length > 0 && (
                  <div className="space-y-1">
                    <Label className="text-xs text-muted-foreground">
                      ICD-10 Codes
                    </Label>
                    <div className="flex flex-wrap gap-1.5">
                      {consultation.icd10_codes.map((code, i) => (
                        <span
                          key={i}
                          className="rounded bg-muted px-2 py-0.5 text-xs font-medium"
                        >
                          {JSON.stringify(code)}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
            </CardContent>
          </Card>

          {/* Complete + AI-drafted discharge summary */}
          {!isCompleted && (
            <div className="flex flex-col gap-2 sm:flex-row">
              <Button
                size="lg"
                className="flex-1"
                disabled={completeMutation.isPending}
                onClick={handleComplete}
              >
                {completeMutation.isPending ? (
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                ) : (
                  <CheckCircle2 className="mr-2 h-4 w-4" />
                )}
                Complete Consultation
              </Button>
              <DischargeSummaryButton
                consultationId={consultation?.id ?? null}
              />
            </div>
          )}
        </div>

        {/* ============ RIGHT COLUMN (2/5) ============ */}
        <div className="space-y-6 lg:col-span-2">
          {/* Prescription Writer */}
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <Pill className="h-4 w-4 text-primary" />
                <CardTitle className="font-heading text-lg">
                  Prescription
                </CardTitle>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              {drugs.map((drug, index) => (
                <div key={index} className="space-y-2 rounded-lg border p-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-muted-foreground">
                      Drug #{index + 1}
                    </span>
                    {drugs.length > 1 && (
                      <Button
                        variant="ghost"
                        size="sm"
                        className="h-6 w-6 p-0 text-destructive hover:text-destructive"
                        onClick={() => handleRemoveDrug(index)}
                        disabled={isCompleted}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </Button>
                    )}
                  </div>
                  <Input
                    placeholder="Drug name"
                    value={drug.drug_name}
                    onChange={(e) =>
                      handleDrugChange(index, "drug_name", e.target.value)
                    }
                    disabled={isCompleted}
                  />
                  <div className="grid grid-cols-3 gap-2">
                    <Input
                      placeholder="Dosage"
                      value={drug.dosage}
                      onChange={(e) =>
                        handleDrugChange(index, "dosage", e.target.value)
                      }
                      disabled={isCompleted}
                    />
                    <Input
                      placeholder="Frequency"
                      value={drug.frequency}
                      onChange={(e) =>
                        handleDrugChange(index, "frequency", e.target.value)
                      }
                      disabled={isCompleted}
                    />
                    <Input
                      placeholder="Duration"
                      value={drug.duration}
                      onChange={(e) =>
                        handleDrugChange(index, "duration", e.target.value)
                      }
                      disabled={isCompleted}
                    />
                  </div>
                </div>
              ))}

              {!isCompleted && (
                <div className="flex gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={handleAddDrug}
                    className="flex-1"
                  >
                    <Plus className="mr-1.5 h-3.5 w-3.5" />
                    Add Drug
                  </Button>
                  <Button
                    size="sm"
                    onClick={handleSavePrescription}
                    disabled={
                      savingRx ||
                      !drugs.some((d) => d.drug_name.trim())
                    }
                    className="flex-1"
                  >
                    {savingRx ? (
                      <Loader2 className="mr-1.5 h-3.5 w-3.5 animate-spin" />
                    ) : (
                      <Save className="mr-1.5 h-3.5 w-3.5" />
                    )}
                    Save Prescription
                  </Button>
                </div>
              )}

              {rxSaved && (
                <p className="flex items-center gap-1.5 text-xs text-success">
                  <CheckCircle2 className="h-3 w-3" />
                  Prescription saved successfully
                </p>
              )}

              {/* Phase 3.5 — pairwise drug-interaction check on every edit. */}
              <DrugInteractionPanel
                drugNames={drugs.map((d) => d.drug_name)}
              />
            </CardContent>
          </Card>

          {/* Lab Orders */}
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <FlaskConical className="h-4 w-4 text-primary" />
                <CardTitle className="font-heading text-lg">
                  Lab Orders
                </CardTitle>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              {!isCompleted && (
                <div className="flex gap-2">
                  <Input
                    placeholder="Test name (e.g. CBC, LFT, RFT)"
                    value={testName}
                    onChange={(e) => setTestName(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") handleOrderLab();
                    }}
                  />
                  <Button
                    size="sm"
                    onClick={handleOrderLab}
                    disabled={orderingLab || !testName.trim()}
                  >
                    {orderingLab ? (
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    ) : (
                      "Order"
                    )}
                  </Button>
                </div>
              )}

              {orderedTests.length > 0 && (
                <div className="space-y-2">
                  <Separator />
                  <p className="text-xs font-medium text-muted-foreground">
                    Ordered Tests
                  </p>
                  {orderedTests.map((test) => (
                    <div
                      key={test.id}
                      className="flex items-center justify-between rounded border px-3 py-2"
                    >
                      <span className="text-sm font-medium">
                        {test.test_name}
                      </span>
                      <StatusBadge status={test.status} />
                    </div>
                  ))}
                </div>
              )}

              {orderedTests.length === 0 && (
                <p className="text-center text-xs text-muted-foreground py-2">
                  No lab tests ordered yet.
                </p>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

function VitalInput({
  label,
  value,
  onChange,
  disabled,
  step,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  disabled?: boolean;
  step?: string;
}) {
  return (
    <div className="space-y-1.5">
      <Label className="text-xs">{label}</Label>
      <Input
        type="number"
        step={step || "1"}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        disabled={disabled}
        placeholder="---"
      />
    </div>
  );
}
