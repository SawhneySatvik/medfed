import apiClient from "./client";
import type {
  NearestFacility,
  TriageChatRequest,
  TriageFinalPayload,
  TriageLanguage,
  TriageStreamEvent,
} from "@/lib/types";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

interface LanguageListResponse {
  items: TriageLanguage[];
}

export async function getLanguages(): Promise<TriageLanguage[]> {
  // The languages endpoint is public (no auth) but apiClient is fine —
  // missing JWT just means no Authorization header is sent.
  const res = await apiClient.get<LanguageListResponse>("/triage/languages");
  return res.data.items;
}

interface NearestFacilitiesResponse {
  items: NearestFacility[];
}

export async function getNearestFacilities(body: {
  latitude: number;
  longitude: number;
  urgency?: "EMERGENCY" | "URGENT" | "ROUTINE";
  limit?: number;
}): Promise<NearestFacility[]> {
  const res = await apiClient.post<NearestFacilitiesResponse>(
    "/triage/nearest-facilities",
    body,
  );
  return res.data.items;
}

export interface StreamCallbacks {
  onEvent: (event: TriageStreamEvent) => void;
  onClose: () => void;
}

/**
 * SSE consumer over POST. Browser-native EventSource is GET-only, so
 * we drive a `fetch`-based ReadableStream and parse the
 * `text/event-stream` frames manually.
 *
 * Returns an `AbortController` so callers can cancel mid-stream (e.g.
 * when the user navigates away or hits a Stop button).
 */
export function streamTriage(
  body: TriageChatRequest,
  callbacks: StreamCallbacks,
): AbortController {
  const controller = new AbortController();

  (async () => {
    try {
      const response = await fetch(`${API_BASE}/triage/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
        body: JSON.stringify(body),
        signal: controller.signal,
      });

      if (!response.ok || !response.body) {
        const text = await response.text().catch(() => "");
        callbacks.onEvent({
          kind: "error",
          message:
            response.status === 429
              ? "Too many requests. Please wait a minute and try again."
              : text || `Request failed (HTTP ${response.status})`,
        });
        callbacks.onClose();
        return;
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        // SSE frames are separated by blank lines. Process complete frames
        // and keep any trailing partial frame in the buffer.
        let separatorIndex = buffer.indexOf("\n\n");
        while (separatorIndex !== -1) {
          const rawFrame = buffer.slice(0, separatorIndex);
          buffer = buffer.slice(separatorIndex + 2);
          const event = parseFrame(rawFrame);
          if (event) callbacks.onEvent(event);
          separatorIndex = buffer.indexOf("\n\n");
        }
      }

      // Drain any final frame (server should always end on `final` or `error`).
      const remaining = parseFrame(buffer.trim());
      if (remaining) callbacks.onEvent(remaining);
    } catch (err) {
      if (controller.signal.aborted) return;
      callbacks.onEvent({
        kind: "error",
        message: (err as Error).message || "Network error",
      });
    } finally {
      callbacks.onClose();
    }
  })();

  return controller;
}

function parseFrame(raw: string): TriageStreamEvent | null {
  if (!raw.trim()) return null;
  let kind: string | null = null;
  const dataLines: string[] = [];
  for (const line of raw.split("\n")) {
    if (line.startsWith("event:")) {
      kind = line.slice("event:".length).trim();
    } else if (line.startsWith("data:")) {
      dataLines.push(line.slice("data:".length).trim());
    }
  }
  if (!kind || dataLines.length === 0) return null;

  let parsed: unknown;
  try {
    parsed = JSON.parse(dataLines.join("\n"));
  } catch {
    return { kind: "error", message: "Malformed event from server" };
  }

  if (kind === "delta") {
    return {
      kind: "delta",
      text: (parsed as { text?: string }).text ?? "",
    };
  }
  if (kind === "final") {
    return { kind: "final", payload: parsed as TriageFinalPayload };
  }
  if (kind === "error") {
    return {
      kind: "error",
      message: (parsed as { text?: string }).text ?? String(parsed),
    };
  }
  return null;
}
