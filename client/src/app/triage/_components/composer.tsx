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
  const [focused, setFocused] = useState(false);
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);

  const speech = useSpeechRecognition({
    locale: sttLocale,
    onFinalTranscript: (final) => {
      setText((prev) => (prev ? `${prev.trimEnd()} ${final}` : final));
    },
  });

  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  }, [text, speech.transcript]);

  const interim =
    speech.listening && speech.transcript ? speech.transcript : "";

  const lastErrorRef = useRef<string | null>(null);
  useEffect(() => {
    if (speech.error && speech.error !== lastErrorRef.current) {
      toast.error(speech.error);
      lastErrorRef.current = speech.error;
    }
    if (!speech.error) lastErrorRef.current = null;
  }, [speech.error]);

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

  const canSend = text.trim().length > 0 && !disabled;

  return (
    <div
      className={`group relative rounded-2xl border bg-card p-2.5 shadow-sm transition-all ${
        focused
          ? "border-teal-300 shadow-md shadow-teal-700/10 ring-2 ring-teal-500/15"
          : "border-border/70 hover:border-border"
      }`}
    >
      <div className="flex items-end gap-2">
        <Textarea
          ref={textareaRef}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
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
                ? "अपने लक्षण बताएं… (Enter भेजें, Shift+Enter नई पंक्ति)"
                : "Describe your symptoms… (Enter to send, Shift+Enter for newline)"
          }
          rows={1}
          maxLength={4000}
          disabled={disabled}
          className="min-h-10 resize-none border-none bg-transparent px-2 py-2 text-[14px] leading-relaxed shadow-none placeholder:text-muted-foreground/70 focus-visible:ring-0"
        />
        <div className="flex shrink-0 items-center gap-1.5 pb-0.5">
          {speech.supported ? (
            <Button
              type="button"
              size="icon"
              variant={speech.listening ? "destructive" : "ghost"}
              onClick={toggleMic}
              disabled={disabled}
              aria-label={
                speech.listening ? "Stop voice input" : "Start voice input"
              }
              title={
                speech.listening
                  ? "Stop voice input"
                  : language === "hi"
                    ? "बोलकर बताएँ"
                    : "Speak your message"
              }
              className={`h-9 w-9 rounded-xl transition-all ${
                speech.listening
                  ? "animate-pulse"
                  : "text-muted-foreground hover:bg-teal-50 hover:text-teal-700"
              }`}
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
              aria-label="Voice input not supported"
              title="Voice input not supported in this browser"
              className="h-9 w-9 rounded-xl"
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
              className="h-9 w-9 rounded-xl shadow-sm"
            >
              <Square className="h-3.5 w-3.5 fill-current" />
            </Button>
          ) : (
            <Button
              type="button"
              size="icon"
              aria-label="Send"
              disabled={!canSend}
              onClick={submit}
              className={`h-9 w-9 rounded-xl shadow-sm transition-all ${
                canSend
                  ? "bg-gradient-to-br from-teal-600 to-teal-700 text-white hover:from-teal-500 hover:to-teal-600 hover:shadow-md"
                  : ""
              }`}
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
