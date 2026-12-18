"use client";

import { useSearchParams } from "next/navigation";
import { Suspense, use } from "react";

import { Widget } from "@/components/widget";

function Embed({ siteKey }: { siteKey: string }) {
  const preview = useSearchParams().get("preview") === "1";
  return <Widget siteKey={siteKey} preview={preview} />;
}

export default function EmbedPage({ params }: { params: Promise<{ key: string }> }) {
  const { key } = use(params);
  return (
    <Suspense fallback={null}>
      <Embed siteKey={key} />
    </Suspense>
  );
}
