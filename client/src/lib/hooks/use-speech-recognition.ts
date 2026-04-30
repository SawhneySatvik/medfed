"use client";

import { useCallback, useEffect, useRef, useState } from "react";

/**
 * Thin Web Speech API wrapper for the triage chatbot's mic button.
 *
 * - Detects browser support (incl. webkit prefix on Safari/iOS).
 * - Picks the BCP-47 locale per language so Hindi voice is recognised
 *   as Hindi, etc. The chosen locale is `recognition.lang` at start
 *   time — changing the prop after `start()` requires a stop+restart.
 * - Surfaces errors via a string state so the UI can toast them.
 *
 * Web Speech API typings aren't in the DOM lib yet; we declare the
 * minimum we need locally and access via `as any` at the constructor.
 */

interface SpeechRecognitionLike {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  start: () => void;
  stop: () => void;
  abort: () => void;
  onresult: ((event: SpeechRecognitionEventLike) => void) | null;
  onerror: ((event: SpeechRecognitionErrorLike) => void) | null;
  onend: (() => void) | null;
}

interface SpeechRecognitionEventLike {
  results: SpeechRecognitionResultListLike;
  resultIndex: number;
}

interface SpeechRecognitionResultListLike {
  length: number;
  [index: number]: SpeechRecognitionResultLike;
}

interface SpeechRecognitionResultLike {
  isFinal: boolean;
  [index: number]: { transcript: string; confidence: number };
}

interface SpeechRecognitionErrorLike {
  error: string;
  message?: string;
}

type SpeechRecognitionConstructor = new () => SpeechRecognitionLike;

function getRecognitionCtor(): SpeechRecognitionConstructor | null {
  if (typeof window === "undefined") return null;
  const w = window as unknown as {
    SpeechRecognition?: SpeechRecognitionConstructor;
    webkitSpeechRecognition?: SpeechRecognitionConstructor;
  };
  return w.SpeechRecognition || w.webkitSpeechRecognition || null;
}

export interface UseSpeechRecognitionOptions {
  /** BCP-47 locale, e.g. `hi-IN`. */
  locale: string;
  /** Called once with the final transcript when the user stops talking. */
  onFinalTranscript?: (text: string) => void;
}

export interface UseSpeechRecognition {
  supported: boolean;
  listening: boolean;
  transcript: string;
  error: string | null;
  start: () => void;
  stop: () => void;
  reset: () => void;
}

export function useSpeechRecognition(
  options: UseSpeechRecognitionOptions,
): UseSpeechRecognition {
  const ctor = getRecognitionCtor();
  const supported = ctor !== null;

  const [listening, setListening] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [error, setError] = useState<string | null>(null);

  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);
  // Track the final-transcript handler in a ref so the latest closure
  // is used without re-binding the SpeechRecognition instance.
  const onFinalRef = useRef(options.onFinalTranscript);
  useEffect(() => {
    onFinalRef.current = options.onFinalTranscript;
  }, [options.onFinalTranscript]);

  const start = useCallback(() => {
    if (!ctor) {
      setError("Voice input is not supported in this browser.");
      return;
    }
    setError(null);
    setTranscript("");

    const rec = new ctor();
    rec.lang = options.locale;
    rec.continuous = false;
    rec.interimResults = true;

    rec.onresult = (event) => {
      let interim = "";
      let final = "";
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const result = event.results[i];
        const text = result[0]?.transcript ?? "";
        if (result.isFinal) final += text;
        else interim += text;
      }
      const combined = (final + interim).trim();
      setTranscript(combined);
      if (final) {
        onFinalRef.current?.(final.trim());
      }
    };

    rec.onerror = (event) => {
      const code = event.error;
      let message = `Speech recognition error: ${code}`;
      if (code === "not-allowed" || code === "service-not-allowed") {
        message = "Microphone access denied. Allow it in your browser settings.";
      } else if (code === "no-speech") {
        message = "Didn't catch that — try speaking again.";
      } else if (code === "audio-capture") {
        message = "No microphone detected.";
      }
      setError(message);
      setListening(false);
    };

    rec.onend = () => {
      setListening(false);
    };

    try {
      rec.start();
      recognitionRef.current = rec;
      setListening(true);
    } catch (exc) {
      setError(
        exc instanceof Error ? exc.message : "Failed to start voice input.",
      );
      setListening(false);
    }
  }, [ctor, options.locale]);

  const stop = useCallback(() => {
    recognitionRef.current?.stop();
    recognitionRef.current = null;
    setListening(false);
  }, []);

  const reset = useCallback(() => {
    setTranscript("");
    setError(null);
  }, []);

  // Abort any in-flight recognition on unmount.
  useEffect(
    () => () => {
      recognitionRef.current?.abort();
      recognitionRef.current = null;
    },
    [],
  );

  return { supported, listening, transcript, error, start, stop, reset };
}
