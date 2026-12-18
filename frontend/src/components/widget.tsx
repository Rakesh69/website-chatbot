"use client";

import { useEffect, useRef, useState } from "react";

import { ApiError, api } from "@/lib/api";
import type { Source, WidgetConfig } from "@/lib/types";

type Turn = {
  role: "visitor" | "assistant";
  body: string;
  sources: Source[];
};

function SourceList({ sources }: { sources: Source[] }) {
  if (sources.length === 0) return null;
  return (
    <div className="sources">
      {sources.map((source) => {
        const example = (() => {
          try {
            return new URL(source.url).hostname.endsWith(".example");
          } catch {
            return true;
          }
        })();
        return example ? (
          <span key={source.url}>{source.title}</span>
        ) : (
          <a key={source.url} href={source.url} target="_blank" rel="noreferrer">
            {source.title}
          </a>
        );
      })}
    </div>
  );
}

export function Widget({ siteKey, preview }: { siteKey: string; preview: boolean }) {
  const [config, setConfig] = useState<WidgetConfig | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [open, setOpen] = useState(preview);
  const [draft, setDraft] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [sending, setSending] = useState(false);
  const threadRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    document.body.classList.add("embed-body");
    return () => document.body.classList.remove("embed-body");
  }, []);

  useEffect(() => {
    let cancelled = false;
    api
      .widget(siteKey)
      .then((next) => {
        if (!cancelled) setConfig(next);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof ApiError ? err.message : "This chat is unavailable.");
      });
    return () => {
      cancelled = true;
    };
  }, [siteKey]);

  useEffect(() => {
    if (preview) return;
    window.parent.postMessage({ source: "website-chatbot", type: "resize", open }, "*");
  }, [open, preview]);

  useEffect(() => {
    threadRef.current?.scrollTo({ top: threadRef.current.scrollHeight });
  }, [turns, sending]);

  async function send(text: string) {
    const message = text.trim();
    if (!message || sending) return;
    setDraft("");
    setSending(true);
    setTurns((current) => [...current, { role: "visitor", body: message, sources: [] }]);
    try {
      const reply = await api.ask(siteKey, message, conversationId);
      setConversationId(reply.conversation_id);
      setTurns((current) => [
        ...current,
        { role: "assistant", body: reply.answer, sources: reply.sources },
      ]);
    } catch (err) {
      const messageText = err instanceof ApiError ? err.message : "The assistant didn't respond.";
      setTurns((current) => [...current, { role: "assistant", body: messageText, sources: [] }]);
    } finally {
      setSending(false);
    }
  }

  if (!open) {
    return (
      <button
        type="button"
        className="launcher"
        style={{ background: config?.accent ?? "#8f3d22" }}
        onClick={() => setOpen(true)}
      >
        Ask
      </button>
    );
  }

  return (
    <div className={preview ? "widget-root preview" : "widget-root"}>
      <section
        className="panel"
        aria-label={config?.bot_name ?? "Chat"}
        style={{ ["--widget-accent" as string]: config?.accent ?? "#8f3d22" }}
      >
        <header>
          <div className="who">
            <span className="mark" style={{ background: config?.accent ?? "#8f3d22" }}>
              {(config?.bot_name ?? "C").slice(0, 1).toUpperCase()}
            </span>
            <div>
              <strong>{config?.bot_name ?? "Chat"}</strong>
              <p>{config?.site_name ?? "Answers from indexed pages"}</p>
            </div>
          </div>
          {preview ? null : (
            <button type="button" onClick={() => setOpen(false)} aria-label="Close chat">
              ×
            </button>
          )}
        </header>
        <div className="thread" ref={threadRef}>
          {error ? <p className="note">{error}</p> : null}
          {config ? (
            <div className="bubble assistant">
              <p>{config.greeting}</p>
            </div>
          ) : null}
          {turns.map((turn, index) => (
            <div key={index} className={`bubble ${turn.role}`}>
              <p>{turn.body}</p>
              <SourceList sources={turn.sources} />
            </div>
          ))}
          {config && turns.length === 0 ? (
            <div className="chips">
              {config.suggestions.map((suggestion) => (
                <button key={suggestion} type="button" onClick={() => void send(suggestion)}>
                  {suggestion}
                </button>
              ))}
            </div>
          ) : null}
        </div>
        <form
          className="composer"
          onSubmit={(event) => {
            event.preventDefault();
            void send(draft);
          }}
        >
          <textarea
            value={draft}
            placeholder="Ask about this site"
            rows={2}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                void send(draft);
              }
            }}
          />
          <button type="submit" disabled={sending || !config} style={{ background: config?.accent ?? "#8f3d22" }}>
            {sending ? "…" : "Send"}
          </button>
        </form>
      </section>
    </div>
  );
}
