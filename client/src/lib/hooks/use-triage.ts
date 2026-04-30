"use client";

import { useCallback, useEffect, useReducer, useRef } from "react";

import { streamTriage } from "@/lib/api/triage";
import type {
  TriageFinalPayload,
  TriageMessage,
  TriageStreamEvent,
  Urgency,
} from "@/lib/types";

const SESSION_KEY = "medflow-triage-session";
const LANGUAGE_KEY = "medflow-triage-language";
const DEFAULT_LANGUAGE = "en";

export type TriageStatus = "idle" | "streaming" | "done" | "error";

export interface AssistantTurn extends TriageMessage {
  role: "assistant";
  /** Set when the `final` event lands. Null while streaming. */
  final: TriageFinalPayload | null;
  /** True until the `final` (or `error`) event closes this turn. */
  inFlight: boolean;
}

export interface UserTurn extends TriageMessage {
  role: "user";
  final?: never;
  inFlight?: never;
}

export type AnyTurn = UserTurn | AssistantTurn;

interface TriageState {
  status: TriageStatus;
  language: string;
  messages: AnyTurn[];
  errorMessage: string | null;
  /** The `final` payload of the most recent assistant turn (drives
   *  the urgency badge + facility-list panel). */
  latestFinal: TriageFinalPayload | null;
}

type Action =
  | { type: "set-language"; code: string }
  | { type: "user-sent"; text: string }
  | { type: "assistant-delta"; text: string }
  | { type: "assistant-final"; payload: TriageFinalPayload }
  | { type: "assistant-error"; message: string }
  | { type: "reset" };

function reducer(state: TriageState, action: Action): TriageState {
  switch (action.type) {
    case "set-language":
      return { ...state, language: action.code };
    case "user-sent":
      return {
        ...state,
        status: "streaming",
        errorMessage: null,
        messages: [
          ...state.messages,
          { role: "user", text: action.text } as UserTurn,
          {
            role: "assistant",
            text: "",
            final: null,
            inFlight: true,
          } as AssistantTurn,
        ],
      };
    case "assistant-delta": {
      const next = state.messages.slice();
      const last = next[next.length - 1];
      if (last?.role === "assistant") {
        next[next.length - 1] = {
          ...last,
          text: last.text + action.text,
        };
      }
      return { ...state, messages: next };
    }
    case "assistant-final": {
      const next = state.messages.slice();
      const last = next[next.length - 1];
      if (last?.role === "assistant") {
        next[next.length - 1] = {
          ...last,
          // Replace accumulated deltas with the canonical reply text in
          // case the live path's chunking diverged from the final value.
          text: action.payload.assistant_reply || last.text,
          final: action.payload,
          inFlight: false,
        };
      }
      return {
        ...state,
        status: "done",
        messages: next,
        latestFinal: action.payload,
      };
    }
    case "assistant-error": {
      const next = state.messages.slice();
      const last = next[next.length - 1];
      if (last?.role === "assistant") {
        next[next.length - 1] = {
          ...last,
          text: last.text || `(${action.message})`,
          inFlight: false,
        };
      }
      return {
        ...state,
        status: "error",
        errorMessage: action.message,
        messages: next,
      };
    }
    case "reset":
      return {
        status: "idle",
        language: state.language,
        messages: [],
        errorMessage: null,
        latestFinal: null,
      };
  }
}

function readPersisted<T>(key: string, fallback: T): T {
  if (typeof window === "undefined") return fallback;
  try {
    const raw = localStorage.getItem(key);
    return raw === null ? fallback : (JSON.parse(raw) as T);
  } catch {
    return fallback;
  }
}

function writePersisted(key: string, value: unknown) {
  if (typeof window === "undefined") return;
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // ignore localStorage errors (private mode, full disk, etc.)
  }
}

function ensureSessionId(): string {
  if (typeof window === "undefined") return "ssr-placeholder";
  const existing = readPersisted<string | null>(SESSION_KEY, null);
  if (existing && typeof existing === "string" && existing.length >= 8) {
    return existing;
  }
  const fresh =
    typeof crypto !== "undefined" && "randomUUID" in crypto
      ? crypto.randomUUID()
      : `mf-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`;
  writePersisted(SESSION_KEY, fresh);
  return fresh;
}

export function useTriage() {
  const [state, dispatch] = useReducer(reducer, undefined as unknown, () => ({
    status: "idle" as const,
    language: readPersisted<string>(LANGUAGE_KEY, DEFAULT_LANGUAGE),
    messages: [] as AnyTurn[],
    errorMessage: null,
    latestFinal: null,
  }));

  const sessionIdRef = useRef<string>("");
  const abortRef = useRef<AbortController | null>(null);

  // Hydrate session id once on the client. Avoid running during SSR.
  useEffect(() => {
    sessionIdRef.current = ensureSessionId();
  }, []);

  // Persist language whenever it changes.
  useEffect(() => {
    writePersisted(LANGUAGE_KEY, state.language);
  }, [state.language]);

  // Cancel any in-flight stream on unmount.
  useEffect(
    () => () => {
      abortRef.current?.abort();
    },
    [],
  );

  const setLanguage = useCallback((code: string) => {
    dispatch({ type: "set-language", code });
  }, []);

  const sendMessage = useCallback(
    (text: string, options?: { latitude?: number; longitude?: number }) => {
      const trimmed = text.trim();
      if (!trimmed || state.status === "streaming") return;
      // Capture history *before* dispatching the user-sent action so
      // we don't include the new user message twice (the backend
      // appends it from `message`).
      const history = state.messages
        .filter(
          (m): m is AnyTurn =>
            m.role === "user" ||
            (m.role === "assistant" && !m.inFlight && m.text.length > 0),
        )
        .map(({ role, text }) => ({ role, text }));

      dispatch({ type: "user-sent", text: trimmed });

      const sessionId = sessionIdRef.current || ensureSessionId();
      sessionIdRef.current = sessionId;

      abortRef.current = streamTriage(
        {
          session_id: sessionId,
          language: state.language,
          message: trimmed,
          history,
          ...(options?.latitude !== undefined
            ? { latitude: options.latitude }
            : {}),
          ...(options?.longitude !== undefined
            ? { longitude: options.longitude }
            : {}),
        },
        {
          onEvent: (event: TriageStreamEvent) => {
            if (event.kind === "delta") {
              dispatch({ type: "assistant-delta", text: event.text });
            } else if (event.kind === "final") {
              dispatch({ type: "assistant-final", payload: event.payload });
            } else if (event.kind === "error") {
              dispatch({ type: "assistant-error", message: event.message });
            }
          },
          onClose: () => {
            abortRef.current = null;
          },
        },
      );
    },
    [state.language, state.messages, state.status],
  );

  const cancel = useCallback(() => {
    abortRef.current?.abort();
    abortRef.current = null;
  }, []);

  const reset = useCallback(() => {
    abortRef.current?.abort();
    abortRef.current = null;
    dispatch({ type: "reset" });
  }, []);

  const latestUrgency: Urgency | null = state.latestFinal?.urgency ?? null;

  return {
    status: state.status,
    language: state.language,
    setLanguage,
    messages: state.messages,
    errorMessage: state.errorMessage,
    latestFinal: state.latestFinal,
    latestUrgency,
    sendMessage,
    cancel,
    reset,
  };
}
