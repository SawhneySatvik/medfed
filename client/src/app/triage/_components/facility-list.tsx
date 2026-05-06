"use client";

import { useEffect } from "react";
import {
  AlertTriangle,
  ExternalLink,
  Heart,
  Hospital,
  Loader2,
  MapPin,
  Navigation,
  ShieldCheck,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useGeolocation } from "@/lib/hooks/use-geolocation";
import { useNearestFacilities } from "@/lib/hooks/use-nearest-facilities";
import type { NearestFacility, Urgency } from "@/lib/types";

interface FacilityListProps {
  urgency: Urgency | null;
  onLocationKnown?: (lat: number, lng: number) => void;
}

const FALLBACK_CITIES = [
  { id: "blr", label: "Bangalore", latitude: 12.9716, longitude: 77.5946 },
  { id: "mum", label: "Mumbai", latitude: 19.076, longitude: 72.8777 },
  { id: "del", label: "Delhi", latitude: 28.6139, longitude: 77.209 },
];

export function FacilityList({ urgency, onLocationKnown }: FacilityListProps) {
  const geo = useGeolocation();
  const { data: facilities, isLoading, isError } = useNearestFacilities({
    latitude: geo.coords?.latitude ?? null,
    longitude: geo.coords?.longitude ?? null,
    urgency,
    limit: 3,
  });

  useEffect(() => {
    if (geo.coords && onLocationKnown) {
      onLocationKnown(geo.coords.latitude, geo.coords.longitude);
    }
  }, [geo.coords, onLocationKnown]);

  if (!urgency) return null;

  return (
    <section className="space-y-3 rounded-2xl border border-border/60 bg-card p-4 shadow-sm">
      <header className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-teal-50 text-teal-700 ring-1 ring-inset ring-teal-100">
            <Hospital className="h-3.5 w-3.5" strokeWidth={2.25} />
          </span>
          <div className="flex flex-col leading-tight">
            <h2 className="font-heading text-[14px] font-semibold tracking-tight">
              Nearest facilities
            </h2>
            {urgency === "EMERGENCY" && (
              <span className="text-[10px] font-medium uppercase tracking-wider text-red-700">
                Emergency-capable only
              </span>
            )}
          </div>
        </div>
        {geo.status === "granted" && (
          <button
            type="button"
            onClick={geo.clear}
            className="rounded-full px-2 py-1 text-[11px] text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
          >
            Reset location
          </button>
        )}
      </header>

      {geo.status === "idle" && <PromptPanel onAllow={geo.request} />}

      {geo.status === "prompting" && (
        <p className="flex items-center gap-2 rounded-lg bg-muted/40 px-3 py-2 text-xs text-muted-foreground">
          <Loader2 className="h-3.5 w-3.5 animate-spin" /> Asking your browser
          for location…
        </p>
      )}

      {(geo.status === "denied" || geo.status === "unavailable") && (
        <ManualFallback
          onPick={(c) => geo.setManual(c.latitude, c.longitude)}
        />
      )}

      {geo.status === "granted" && (
        <FacilityRows
          loading={isLoading}
          isError={isError}
          rows={facilities ?? []}
        />
      )}
    </section>
  );
}

function PromptPanel({ onAllow }: { onAllow: () => void }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-dashed border-teal-200 bg-teal-50/50 p-3">
      <div className="flex items-start gap-2.5">
        <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-teal-100 text-teal-700">
          <Navigation className="h-3.5 w-3.5" strokeWidth={2.25} />
        </span>
        <div className="space-y-0.5">
          <p className="text-[13px] font-medium text-foreground">
            Find hospitals near you
          </p>
          <p className="text-[11px] text-muted-foreground">
            Used only for this session — never stored.
          </p>
        </div>
      </div>
      <Button
        size="sm"
        onClick={onAllow}
        className="h-8 rounded-full bg-gradient-to-br from-teal-600 to-teal-700 px-3.5 text-[12px] shadow-sm hover:from-teal-500 hover:to-teal-600"
      >
        <ShieldCheck className="mr-1.5 h-3.5 w-3.5" />
        Allow location
      </Button>
    </div>
  );
}

function ManualFallback({
  onPick,
}: {
  onPick: (city: (typeof FALLBACK_CITIES)[number]) => void;
}) {
  return (
    <div className="space-y-2 rounded-xl border border-amber-200/70 bg-amber-50/70 p-3 text-xs">
      <p className="flex items-start gap-1.5 text-amber-900">
        <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
        Couldn&apos;t access your location. Pick a city to see seeded hospitals
        in our demo network:
      </p>
      <Select
        onValueChange={(id) => {
          const city = FALLBACK_CITIES.find((c) => c.id === id);
          if (city) onPick(city);
        }}
      >
        <SelectTrigger className="h-9 w-full rounded-lg bg-card text-xs">
          <SelectValue placeholder="Choose a city" />
        </SelectTrigger>
        <SelectContent>
          {FALLBACK_CITIES.map((c) => (
            <SelectItem key={c.id} value={c.id}>
              {c.label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}

interface FacilityRowsProps {
  loading: boolean;
  isError: boolean;
  rows: NearestFacility[];
}

function FacilityRows({ loading, isError, rows }: FacilityRowsProps) {
  if (loading) {
    return (
      <p className="flex items-center gap-2 rounded-lg bg-muted/40 px-3 py-2 text-xs text-muted-foreground">
        <Loader2 className="h-3.5 w-3.5 animate-spin" /> Finding the closest
        hospitals…
      </p>
    );
  }
  if (isError) {
    return (
      <p className="rounded-lg bg-destructive/5 px-3 py-2 text-xs text-destructive">
        Couldn&apos;t reach the facility-routing service. Try again in a moment.
      </p>
    );
  }
  if (rows.length === 0) {
    return (
      <p className="rounded-lg bg-muted/40 px-3 py-2 text-xs text-muted-foreground">
        No hospitals match this urgency in our network for your area.
      </p>
    );
  }
  return (
    <ul className="space-y-2">
      {rows.map((row, i) => (
        <li
          key={row.hospital_id}
          className="group flex items-center gap-3 rounded-xl border border-border/60 bg-background/40 p-3 transition-all hover:border-teal-200 hover:bg-teal-50/30 hover:shadow-sm"
        >
          <span
            className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-[12px] font-bold tabular-nums ring-1 ring-inset ${
              i === 0
                ? "bg-teal-50 text-teal-700 ring-teal-100"
                : "bg-muted/60 text-muted-foreground ring-border/50"
            }`}
          >
            {i + 1}
          </span>
          <div className="min-w-0 flex-1 space-y-0.5">
            <p className="truncate text-[14px] font-semibold leading-tight text-foreground">
              {row.name}
            </p>
            <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-muted-foreground">
              <span className="inline-flex items-center gap-1">
                <MapPin className="h-3 w-3" />
                {row.city ?? "—"}
              </span>
              <span className="text-muted-foreground/40">·</span>
              <span className="inline-flex items-center gap-1 font-medium text-foreground/80 tabular-nums">
                {row.distance_km.toFixed(1)} km
              </span>
              {row.is_emergency_capable && (
                <>
                  <span className="text-muted-foreground/40">·</span>
                  <span className="inline-flex items-center gap-0.5 rounded-full bg-rose-50 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-rose-700 ring-1 ring-inset ring-rose-100">
                    <Heart className="h-2.5 w-2.5" strokeWidth={2.5} />
                    ER
                  </span>
                </>
              )}
            </div>
          </div>
          <Button
            asChild
            size="sm"
            variant="outline"
            className="shrink-0 rounded-full border-border/70 bg-card text-[11px] shadow-sm transition-colors group-hover:border-teal-300 group-hover:bg-white group-hover:text-teal-700"
          >
            <a
              href={row.maps_directions_url}
              target="_blank"
              rel="noopener noreferrer"
            >
              <ExternalLink className="mr-1 h-3 w-3" />
              Directions
            </a>
          </Button>
        </li>
      ))}
    </ul>
  );
}
