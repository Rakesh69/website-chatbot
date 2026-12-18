import Link from "next/link";

import { Brand } from "@/components/brand";
import { ThemeToggle } from "@/components/theme-toggle";

export default function HomePage() {
  return (
    <div className="home">
      <header className="topbar">
        <Brand />
        <nav>
          <ThemeToggle />
          <Link href="/login">Sign in</Link>
          <Link className="btn" href="/register">
            Create an account
          </Link>
        </nav>
      </header>
      <main className="sheet">
        <p className="kicker">Crawl one site. Answer from those pages.</p>
        <h1>A chat widget that stays on your site.</h1>
        <p className="lede">
          Point it at a public URL. It reads that host, then answers visitor questions from those
          pages and links the one it used. If the site doesn&apos;t cover the question, it says so.
        </p>
        <div className="actions">
          <Link className="btn" href="/register">
            Create an account
          </Link>
          <Link className="btn secondary" href="/login">
            Sign in
          </Link>
        </div>
        <ol className="facts">
          <li>
            <span>01</span>
            <strong>One host, with a cap</strong>
            <p>Depth and page count are set per site. Private and loopback addresses are refused.</p>
          </li>
          <li>
            <span>02</span>
            <strong>A key for visitors</strong>
            <p>The snippet carries a public site key. Crawl runs and transcripts stay in this console.</p>
          </li>
          <li>
            <span>03</span>
            <strong>Works without an API key</strong>
            <p>The default answerer quotes the closest sentences. Switch to OpenAI when you want a written reply.</p>
          </li>
        </ol>
      </main>
    </div>
  );
}
