"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { Shell } from "@/components/shell";
import { ApiError, api } from "@/lib/api";
import type { Site } from "@/lib/types";

function SiteList() {
  const router = useRouter();
  const [sites, setSites] = useState<Site[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  useEffect(() => {
    api
      .sites()
      .then(setSites)
      .catch((err: unknown) => {
        setError(err instanceof ApiError ? err.message : "Couldn't load sites.");
        setSites([]);
      });
  }, []);

  async function loadSample() {
    setPending(true);
    setError(null);
    try {
      const site = await api.loadSample();
      router.push(`/sites/${site.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't load the sample.");
      setPending(false);
    }
  }

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Sites</h1>
          <p className="muted">Each site has its own crawl and widget key.</p>
        </div>
        <div className="actions" style={{ margin: 0 }}>
          <Link className="btn" href="/sites/new">
            + Add a site
          </Link>
          <button type="button" className="btn secondary" onClick={() => void loadSample()} disabled={pending}>
            {pending ? "Indexing…" : "Load sample site"}
          </button>
        </div>
      </div>
      {error ? <p className="note">{error}</p> : null}
      {sites === null ? <p className="muted">Loading…</p> : null}
      {sites && sites.length === 0 ? (
        <div className="panel-card">
          <p className="empty">No sites yet. Add a URL, or load Marlow Instruments to try the widget offline.</p>
        </div>
      ) : null}
      {sites && sites.length > 0 ? (
        <div className="table-card">
          <table>
            <thead>
              <tr>
                <th>Site</th>
                <th>Status</th>
                <th className="num">Pages</th>
              </tr>
            </thead>
            <tbody>
              {sites.map((site) => (
                <tr key={site.id}>
                  <td data-label="Site">
                    <Link className="site-name" href={`/sites/${site.id}`}>
                      {site.name}
                    </Link>
                    <div className="muted">{site.host}</div>
                  </td>
                  <td data-label="Status">
                    <span className={`pill ${site.status}`}>{site.status}</span>
                  </td>
                  <td className="num" data-label="Pages">
                    {site.page_count}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </>
  );
}

export default function SitesPage() {
  return (
    <Shell>
      <SiteList />
    </Shell>
  );
}
