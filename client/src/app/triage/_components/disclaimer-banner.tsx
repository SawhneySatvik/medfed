import { Info } from "lucide-react";

export function DisclaimerBanner() {
  return (
    <div className="flex items-start gap-2 rounded-md bg-amber-50 px-3 py-2 text-[12px] text-amber-900">
      <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />
      <p className="leading-snug">
        This is <strong>not medical advice</strong>. MedFlow Triage helps you
        decide where to go — it doesn&apos;t diagnose. Call{" "}
        <strong>108</strong> for life-threatening emergencies in India.
      </p>
    </div>
  );
}
