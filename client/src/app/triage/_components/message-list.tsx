"use client";

import { useEffect, useRef } from "react";

import type { AnyTurn } from "@/lib/hooks/use-triage";

import { AssistantBubble, UserBubble } from "./message-bubble";

interface MessageListProps {
  messages: AnyTurn[];
}

export function MessageList({ messages }: MessageListProps) {
  const endRef = useRef<HTMLDivElement | null>(null);

  // Auto-scroll on every change in message length OR the last message text
  // length (so streaming deltas keep us pinned to the bottom).
  const lastLength =
    messages.length > 0 ? messages[messages.length - 1].text.length : 0;
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages.length, lastLength]);

  if (messages.length === 0) {
    return null;
  }

  return (
    <div className="space-y-4 px-1 py-2">
      {messages.map((msg, i) => {
        if (msg.role === "user") {
          return <UserBubble key={`u-${i}`} text={msg.text} />;
        }
        return (
          <AssistantBubble
            key={`a-${i}`}
            text={msg.text}
            inFlight={msg.inFlight}
            final={msg.final}
          />
        );
      })}
      <div ref={endRef} />
    </div>
  );
}
