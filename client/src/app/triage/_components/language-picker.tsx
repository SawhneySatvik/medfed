"use client";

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
    return <Skeleton className="h-9 w-44" />;
  }

  const languages = data && data.length > 0 ? data : FALLBACK;

  return (
    <Select value={value} onValueChange={onChange} disabled={disabled}>
      <SelectTrigger className="h-9 w-44">
        <SelectValue placeholder="Pick language" />
      </SelectTrigger>
      <SelectContent>
        {languages.map((lang) => (
          <SelectItem key={lang.code} value={lang.code}>
            {lang.name}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}
