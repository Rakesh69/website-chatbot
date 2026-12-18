"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";

import { ApiError, api } from "@/lib/api";
import type { ConversationPreview, CrawlRun, IndexedPage, Site, Transcript } from "@/lib/types";

function pathOf(url: string) {
  try {
    return new URL(url).pathname || "/";
  } catch {
    return url;
  }
}

function when(value: string | null) {
  if (!value) return "—";
  return new Date(value).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

export function SiteWorkspace({ siteId }: { siteId: number }) {
  const router = useRouter();
  const [site, setSite] = useState<Site | null>(null);
  const [pages, setPages] = useState<IndexedPage[]>([]);
  const [crawls, setCrawls] = useState<CrawlRun[]>([]);
  const [conversations, setConversations] = useState<ConversationPreview[]>([]);
  const [transcript, setTranscript] = useState<Transcript | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [botName, setBotName] = useState("");
  const [greeting, setGreeting] = useState("");
  const [accent, setAccent] = useState("#9a3412");
  const [suggestions, setSuggestions] = useState("");
  const [previewRev, setPreviewRev] = useState(0);
  const formReady = useRef(false);
  const requestId = useRef(0);

  function applyForm(next: Site) {
    setBotName(next.bot_name);
    setGreeting(next.greeting);
    setAccent(next.accent);
    setSuggestions(next.suggestions.join("\n"));
  }

  const load = useCallback(async () => {
    const ticket = ++requestId.current;
    const [nextSite, nextPages, nextCrawls, nextConversations] = await Promise.all([
      api.site(siteId),
      api.pages(siteId),
      api.crawls(siteId),
      api.conversations(siteId),
    ]);
    if (ticket !== requestId.current) return null;
    setSite(nextSite);
    setPages(nextPages);
    setCrawls(nextCrawls);
    setConversations(nextConversations);
    if (!formReady.current) {
      setBotName(nextSite.bot_name);
      setGreeting(nextSite.greeting);
      setAccent(nextSite.accent);
      setSuggestions(nextSite.suggestions.join("\n"));
      formReady.current = true;
    }
    return nextSite;
  }, [siteId]);

  useEffect(() => {
    formReady.current = false;
    let cancelled = false;
    load().catch((err: unknown) => {
      if (!cancelled) setError(err instanceof ApiError ? err.message : "Couldn't load this site.");
    });
    return () => {
      cancelled = true;
    };
  }, [load]);

  useEffect(() => {
    if (site?.status !== "crawling") return;
    const timer = window.setInterval(() => {
      load().catch(() => undefined);
    }, 2000);
    return () => window.clearInterval(timer);
  }, [site?.status, load]);

  async function crawl() {
    setError(null);
    try {
      await api.crawl(siteId);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Crawl didn't start.");
    }
  }

  async function saveWidget(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    setSaved(false);
    try {
      const next = await api.updateSite(siteId, {
        bot_name: botName,
        greeting,
        accent,
        suggestions: suggestions
          .split("\n")
          .map((line) => line.trim())
          .filter(Boolean),
      });
      setSite(next);
      applyForm(next);
      setPreviewRev((value) => value + 1);
      setSaved(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't save the widget.");
    }
  }

  async function remove() {
    if (!site) return;
    if (!window.confirm(`Delete ${site.name}? The widget key will stop working.`)) return;
    await api.deleteSite(siteId);
    router.push("/sites");
  }

  async function openTranscript(id: number) {
    setTranscript(await api.transcript(siteId, id));
  }

  if (error && !site) {
    return <p className="note">{error}</p>;
  }
  if (!site) return <p className="muted">Loading site…</p>;

  const origin = typeof window === "undefined" ? "" : window.location.origin;
  const snippet = `<script src="${origin}/widget.js" data-site="${site.public_key}" async></script>`;

  return (
    <>
      <div className="page-head">
        <div>
          <p className="kicker">
            <Link href="/sites">Sites</Link>
            {" / "}
            {site.host}
          </p>
          <h1>{site.name}</h1>
          <p className="muted">
            <span className={`pill ${site.status}`}>{site.status}</span>
            {" · "}
            {site.page_count} pages
            {site.last_crawled_at ? ` · last crawl ${when(site.last_crawled_at)}` : ""}
          </p>
        </div>
        <div className="actions" style={{ margin: 0 }}>
          <button type="button" className="btn" onClick={() => void crawl()} disabled={site.status === "crawling"}>
            {site.status === "crawling" ? "Crawling…" : "Crawl now"}
          </button>
          <button type="button" className="btn danger" onClick={() => void remove()}>
            Delete
          </button>
        </div>
      </div>

      {error ? <p className="note">{error}</p> : null}
      {site.last_error ? <p className="note">{site.last_error}</p> : null}

      <section className="section panel-card">
        <h2>Pages</h2>
        {pages.length === 0 ? (
          <p className="empty">Nothing indexed yet. Crawl stores the readable pages on {site.host}.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Page</th>
                <th className="num">Words</th>
                <th>Fetched</th>
              </tr>
            </thead>
            <tbody>
              {pages.map((page) => (
                <tr key={page.id}>
                  <td data-label="Page">
                    <div>{page.title}</div>
                    <div className="muted">{pathOf(page.url)}</div>
                  </td>
                  <td className="num" data-label="Words">
                    {page.word_count}
                  </td>
                  <td data-label="Fetched">{when(page.fetched_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        {crawls.length > 0 ? (
          <p className="muted">
            Last run: {crawls[0].note || crawls[0].status} · {when(crawls[0].finished_at || crawls[0].started_at)}
          </p>
        ) : null}
      </section>

      <section className="section panel-card">
        <h2>Widget</h2>
        <div className="split">
          <form className="form" onSubmit={(event) => void saveWidget(event)}>
            <label>
              Name on the widget
              <input value={botName} onChange={(event) => setBotName(event.target.value)} />
            </label>
            <label>
              Greeting
              <textarea value={greeting} onChange={(event) => setGreeting(event.target.value)} />
            </label>
            <label>
              Accent
              <span className="accent-row">
                <input
                  type="color"
                  aria-label="Accent color"
                  value={/^#[0-9a-fA-F]{6}$/.test(accent) ? accent : "#9a3412"}
                  onChange={(event) => setAccent(event.target.value)}
                />
                <input
                  type="text"
                  value={accent}
                  onChange={(event) => setAccent(event.target.value)}
                  spellCheck={false}
                />
              </span>
            </label>
            <label>
              Suggested questions, one per line
              <textarea
                value={suggestions}
                onChange={(event) => setSuggestions(event.target.value)}
                placeholder={"What does shipping cost?\nHow long is the warranty?"}
              />
            </label>
            <div className="actions" style={{ margin: 0 }}>
              <button className="btn" type="submit">
                Save widget
              </button>
              {saved ? <span className="ok">Saved.</span> : null}
            </div>
            <label>
              Paste this before the closing body tag. The script is served by this console.
              <textarea className="snippet" readOnly value={snippet} rows={3} />
            </label>
          </form>
          <iframe
            className="preview-frame"
            title="Widget preview"
            src={`/embed/${site.public_key}?preview=1&rev=${previewRev}`}
          />
        </div>
      </section>

      <section className="section panel-card">
        <h2>Questions visitors asked</h2>
        {conversations.length === 0 ? (
          <p className="empty">No conversations yet. The preview on the right writes them here.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Question</th>
                <th>Started</th>
              </tr>
            </thead>
            <tbody>
              {conversations.map((conversation) => (
                <tr key={conversation.id}>
                  <td data-label="Question">
                    <button type="button" className="row-btn" onClick={() => void openTranscript(conversation.id)}>
                      {conversation.preview}
                    </button>
                  </td>
                  <td data-label="Started">{when(conversation.started_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        {transcript ? (
          <div className="transcript">
            {transcript.messages.map((message) => (
              <div key={message.id} className={`bubble ${message.role}`}>
                <p>{message.body}</p>
              </div>
            ))}
          </div>
        ) : null}
      </section>
    </>
  );
}
