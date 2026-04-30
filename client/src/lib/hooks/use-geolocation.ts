"use client";

import { useCallback, useEffect, useState } from "react";

const STORAGE_KEY = "medflow-triage-geo";

export type GeoStatus = "idle" | "prompting" | "granted" | "denied" | "unavailable";

export interface GeoCoords {
  latitude: number;
  longitude: number;
  source: "browser" | "manual";
}

interface PersistedGeo extends GeoCoords {
  ts: number;
}

const TTL_MS = 60 * 60 * 1000; // 1 hour

function readPersisted(): PersistedGeo | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as PersistedGeo;
    if (
      typeof parsed.latitude === "number" &&
      typeof parsed.longitude === "number" &&
      Date.now() - parsed.ts < TTL_MS
    ) {
      return parsed;
    }
  } catch {
    // ignore
  }
  return null;
}

function writePersisted(coords: GeoCoords) {
  if (typeof window === "undefined") return;
  try {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({ ...coords, ts: Date.now() }),
    );
  } catch {
    // ignore
  }
}

export function useGeolocation() {
  const [status, setStatus] = useState<GeoStatus>("idle");
  const [coords, setCoords] = useState<GeoCoords | null>(null);

  // Hydrate from localStorage on mount.
  useEffect(() => {
    const cached = readPersisted();
    if (cached) {
      setCoords(cached);
      setStatus("granted");
    }
  }, []);

  const request = useCallback(() => {
    if (typeof window === "undefined" || !navigator.geolocation) {
      setStatus("unavailable");
      return;
    }
    setStatus("prompting");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const next: GeoCoords = {
          latitude: pos.coords.latitude,
          longitude: pos.coords.longitude,
          source: "browser",
        };
        setCoords(next);
        setStatus("granted");
        writePersisted(next);
      },
      () => {
        setStatus("denied");
      },
      { enableHighAccuracy: false, maximumAge: 60_000, timeout: 10_000 },
    );
  }, []);

  const setManual = useCallback((latitude: number, longitude: number) => {
    const next: GeoCoords = { latitude, longitude, source: "manual" };
    setCoords(next);
    setStatus("granted");
    writePersisted(next);
  }, []);

  const clear = useCallback(() => {
    setCoords(null);
    setStatus("idle");
    if (typeof window !== "undefined") {
      try {
        localStorage.removeItem(STORAGE_KEY);
      } catch {
        // ignore
      }
    }
  }, []);

  return {
    status,
    coords,
    request,
    setManual,
    clear,
  };
}
