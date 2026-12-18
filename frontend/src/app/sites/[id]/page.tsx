"use client";

import { use } from "react";

import { Shell } from "@/components/shell";
import { SiteWorkspace } from "@/components/site-workspace";

export default function SitePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const siteId = Number(id);
  return (
    <Shell>
      {Number.isInteger(siteId) ? <SiteWorkspace siteId={siteId} /> : <p className="note">Unknown site.</p>}
    </Shell>
  );
}
