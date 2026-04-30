"use client";

import { Mic, MicOff, Send, Square } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { useSpeechRecognition } from "@/lib/hooks/use-speech-recognition";

interface ComposerProps {
  disabled: boolean;
  isStreaming: boolean;
  onSend: (text: string) => void;
  onStop: () => void;
  language: string;
  /** BCP-47 locale resolved by ChatShell from the languages query. */
  sttLocale: string;
}

export function Composer({
  disabled,
  isStreaming,
  onSend,
  onStop,
  language,
  sttLocale,
}: ComposerProps) {
  const [text, setText] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);

  const speech = useSpeechRecognition({
    locale: sttLocale,
    onFinalTranscript: (final) => {
      // Append (with a space) so a partial typed message isn't clobbered.
      setText((prev) => (prev ? `${prev.trimEnd()} ${final}` : final));
    },
  });

  // Auto-grow the textarea up to ~5 rows.
  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 140)}px`;
  }, [text, speech.transcript]);

  // Show interim transcript inline beneath the textarea while listening.
  const interim =
    speech.listening && speech.transcript ? speech.transcript : "";

  // Surface speech errors as toasts (only when a new error string lands).
  const lastErrorRef = useRef<string | null>(null);
  useEffect(() => {
    if (speech.error && speech.error !== lastErrorRef.current) {
      toast.error(speech.error);
      lastErrorRef.current = speech.error;
    }
    if (!speech.error) lastErrorRef.current = null;
  }, [speech.error]);

  // Stop listening if the user starts streaming a chat reply.
  useEffect(() => {
    if (disabled && speech.listening) speech.stop();
  }, [disabled, speech]);

  const submit = () => {
    const trimmed = text.trim();
    if (!trimmed || disabled) return;
    if (speech.listening) speech.stop();
    onSend(trimmed);
    setText("");
    speech.reset();
  };

  const toggleMic = () => {
    if (speech.listening) speech.stop();
    else speech.start();
  };

  return (
    <div className="rounded-2xl border bg-card p-2 shadow-sm">
      <div className="flex items-end gap-2">
        <Textarea
          ref={textareaRef}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              submit();
            }
          }}
          placeholder={
            speech.listening
              ? language === "hi"
                ? "सुन रहे हैं…"
                : "Listening…"
              : language === "hi"
                ? "अपने लक्षण बताएं… (Enter to send, Shift+Enter for newline)"
                : "Describe your symptoms… (Enter to send, Shift+Enter for newline)"
          }
          rows={1}
          maxLength={4000}
          disabled={disabled}
          className="min-h-9 resize-none border-none bg-transparent shadow-none focus-visible:ring-0"
        />
        <div className="flex shrink-0 items-center gap-1.5">
          {speech.supported ? (
            <Button
              type="button"
              size="icon"
              variant={speech.listening ? "destructive" : "ghost"}
              onClick={toggleMic}
              disabled={disabled}
              aria-label={speech.listening ? "Stop voice input" : "Start voice input"}
              title={
                speech.listening
                  ? "Stop voice input"
                  : language === "hi"
                    ? "बोलकर बताएँ"
                    : "Speak your message"
              }
              className={
                speech.listening
                  ? "animate-pulse"
                  : ""
              }
            >
              {speech.listening ? (
                <MicOff className="h-4 w-4" />
              ) : (
                <Mic className="h-4 w-4" />
              )}
            </Button>
          ) : (
            <Button
              type="button"
              size="icon"
              variant="ghost"
              disabled
              aria-label="Voice input not supported in this browser"
              title="Voice input not supported"
            >
              <Mic className="h-4 w-4 opacity-40" />
            </Button>
          )}
          {isStreaming ? (
            <Button
              type="button"
              size="icon"
              variant="destructive"
              aria-label="Stop"
              onClick={onStop}
            >
              <Square className="h-4 w-4" />
            </Button>
          ) : (
            <Button
              type="button"
              size="icon"
              aria-label="Send"
              disabled={!text.trim() || disabled}
              onClick={submit}
            >
              <Send className="h-4 w-4" />
            </Button>
          )}
        </div>
      </div>
      {interim && (
        <p className="mt-1.5 px-2 text-xs italic text-muted-foreground">
          {interim}
        </p>
      )}
    </div>
  );
}
