"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Shell } from "@/components/shell";
import { ApiError, api } from "@/lib/api";

function NewSiteForm() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [startUrl, setStartUrl] = useState("https://");
  const [maxPages, setMaxPages] = useState(25);
  const [maxDepth, setMaxDepth] = useState(2);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function onSubmit(event: React.FormEvent) {
    event.preventDefault();
    setPending(true);
    setError(null);
    try {
      const site = await api.createSite({
        name,
        start_url: startUrl,
        max_pages: maxPages,
        max_depth: maxDepth,
      });
      router.push(`/sites/${site.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't add that site.");
      setPending(false);
    }
  }

  return (
    <>
      <p className="kicker">
        <Link href="/sites">Sites</Link>
      </p>
      <h1>Add a site</h1>
      <p className="lede">
        The crawl starts at this URL and follows links on the same host, up to the page and depth
        limits. It does not log in, and it skips private addresses.
      </p>
      <form className="form panel-card" onSubmit={(event) => void onSubmit(event)}>
        <label>
          Name
          <input value={name} onChange={(event) => setName(event.target.value)} required />
        </label>
        <label>
          Start URL
          <input
            type="url"
            value={startUrl}
            onChange={(event) => setStartUrl(event.target.value)}
            required
          />
        </label>
        <label>
          Page cap
          <input
            type="number"
            min={1}
            max={100}
            value={maxPages}
            onChange={(event) => setMaxPages(Number(event.target.value))}
          />
        </label>
        <label>
          Link depth
          <select value={maxDepth} onChange={(event) => setMaxDepth(Number(event.target.value))}>
            <option value={0}>Just the start URL</option>
            <option value={1}>One hop</option>
            <option value={2}>Two hops</option>
            <option value={3}>Three hops</option>
            <option value={4}>Four hops</option>
          </select>
        </label>
        {error ? <p className="note">{error}</p> : null}
        <button className="btn" type="submit" disabled={pending}>
          {pending ? "Saving…" : "Save site"}
        </button>
      </form>
    </>
  );
}

export default function NewSitePage() {
  return (
    <Shell>
      <NewSiteForm />
    </Shell>
  );
}
