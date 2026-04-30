"use client";

import { useEffect } from "react";
import {
  AlertTriangle,
  ExternalLink,
  Loader2,
  MapPin,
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

// Manual fallback cities so the demo still works when geolocation is
// denied — the coordinates target our seeded hospitals.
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

  // Notify parent (ChatShell) once we have coords so subsequent chat
  // payloads can include them for analytics.
  useEffect(() => {
    if (geo.coords && onLocationKnown) {
      onLocationKnown(geo.coords.latitude, geo.coords.longitude);
    }
  }, [geo.coords, onLocationKnown]);

  if (!urgency) return null;

  return (
    <section className="space-y-2 rounded-lg border bg-card p-3 shadow-sm">
      <header className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <MapPin className="h-4 w-4 text-primary" />
          <h2 className="font-heading text-sm font-semibold">
            Nearest facilities
          </h2>
          {urgency === "EMERGENCY" && (
            <span className="rounded-full bg-red-100 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-red-900">
              Emergency-capable only
            </span>
          )}
        </div>
        {geo.status === "granted" && (
          <button
            type="button"
            onClick={geo.clear}
            className="text-[11px] text-muted-foreground underline-offset-2 hover:underline"
          >
            Reset location
          </button>
        )}
      </header>

      {geo.status === "idle" && <PromptPanel onAllow={geo.request} />}

      {geo.status === "prompting" && (
        <p className="flex items-center gap-2 text-xs text-muted-foreground">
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
    <div className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-dashed bg-muted/30 p-2.5 text-xs text-muted-foreground">
      <p className="leading-snug">
        Share your location to surface the closest hospitals. We don&apos;t
        store it.
      </p>
      <Button size="sm" onClick={onAllow}>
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
    <div className="space-y-2 rounded-md border border-amber-200 bg-amber-50 p-2.5 text-xs">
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
        <SelectTrigger className="h-8 w-full text-xs">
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
      <p className="flex items-center gap-2 text-xs text-muted-foreground">
        <Loader2 className="h-3.5 w-3.5 animate-spin" /> Finding the closest
        hospitals…
      </p>
    );
  }
  if (isError) {
    return (
      <p className="text-xs text-destructive">
        Couldn&apos;t reach the facility-routing service. Try again in a moment.
      </p>
    );
  }
  if (rows.length === 0) {
    return (
      <p className="text-xs text-muted-foreground">
        No hospitals match this urgency in our network for your area.
      </p>
    );
  }
  return (
    <ul className="space-y-1.5">
      {rows.map((row) => (
        <li
          key={row.hospital_id}
          className="flex items-center justify-between gap-2 rounded-md border px-2.5 py-2 text-xs"
        >
          <div className="min-w-0 flex-1 space-y-0.5">
            <p className="truncate text-sm font-medium">{row.name}</p>
            <p className="truncate text-[11px] text-muted-foreground">
              {row.city ?? "—"} · {row.distance_km.toFixed(1)} km
              {row.is_emergency_capable ? " · ER" : ""}
            </p>
          </div>
          <Button
            asChild
            size="sm"
            variant="outline"
            className="shrink-0 text-[11px]"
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
