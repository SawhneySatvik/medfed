"use client";

import { Globe2 } from "lucide-react";
import { useQuery } from "@tanstack/react-query";

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { getLanguages } from "@/lib/api/triage";
import { queryKeys } from "@/lib/constants/query-keys";

interface LanguagePickerProps {
  value: string;
  onChange: (code: string) => void;
  disabled?: boolean;
}

const FALLBACK = [
  { code: "en", name: "English", stt_locale: "en-IN" },
  { code: "hi", name: "हिन्दी (Hindi)", stt_locale: "hi-IN" },
];

export function LanguagePicker({ value, onChange, disabled }: LanguagePickerProps) {
  const { data, isLoading } = useQuery({
    queryKey: queryKeys.triage.languages,
    queryFn: getLanguages,
    staleTime: 5 * 60 * 1000,
  });

  if (isLoading) {
    return <Skeleton className="h-9 w-44 rounded-full" />;
  }

  const languages = data && data.length > 0 ? data : FALLBACK;

  return (
    <Select value={value} onValueChange={onChange} disabled={disabled}>
      <SelectTrigger className="h-9 w-auto min-w-[11rem] gap-2 rounded-full border-border/70 bg-card pl-3 pr-3 text-[13px] font-medium shadow-sm transition-colors hover:border-teal-300 hover:bg-teal-50/40 focus:ring-teal-500/20 data-[state=open]:border-teal-300 data-[state=open]:bg-teal-50/40">
        <Globe2 className="h-3.5 w-3.5 text-teal-700" strokeWidth={2.25} />
        <SelectValue placeholder="Pick language" />
      </SelectTrigger>
      <SelectContent className="rounded-xl">
        {languages.map((lang) => (
          <SelectItem
            key={lang.code}
            value={lang.code}
            className="rounded-md"
          >
            {lang.name}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}
