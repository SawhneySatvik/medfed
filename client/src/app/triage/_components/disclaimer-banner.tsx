import { Info } from "lucide-react";

export function DisclaimerBanner() {
  return (
    <div className="flex items-start gap-2.5 rounded-xl border border-amber-200/60 bg-amber-50/70 px-3.5 py-2.5 text-[12px] text-amber-900 backdrop-blur-sm">
      <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-amber-100 text-amber-700 ring-1 ring-inset ring-amber-200">
        <Info className="h-3 w-3" strokeWidth={2.25} />
      </span>
      <p className="leading-snug">
        This is <strong className="font-semibold">not medical advice</strong>.
        MedFlow Triage helps you decide where to go — it doesn&apos;t diagnose.
        Call <strong className="font-semibold">108</strong> for life-threatening
        emergencies in India.
      </p>
    </div>
  );
}
