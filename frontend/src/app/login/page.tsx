"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";

import { Brand } from "@/components/brand";
import { ThemeToggle } from "@/components/theme-toggle";
import { useAuth } from "@/components/auth-provider";
import { ApiError, api } from "@/lib/api";

function LoginForm() {
  const { signIn } = useAuth();
  const router = useRouter();
  const next = useSearchParams().get("next") || "/sites";
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function onSubmit(event: React.FormEvent) {
    event.preventDefault();
    setPending(true);
    setError(null);
    try {
      const result = await api.login(email, password);
      signIn(result.token, result.user);
      const dest = next.startsWith("/") && !next.startsWith("//") ? next : "/sites";
      router.replace(dest);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Sign in failed.");
      setPending(false);
    }
  }

  return (
    <div className="auth-screen">
      <ThemeToggle />
      <form className="auth-card" onSubmit={(event) => void onSubmit(event)}>
        <Brand />
        <h1>Welcome back</h1>
        <p className="lede">Sign in to manage sites, crawls, and the widget.</p>
        <div className="form">
          <label>
            Email
            <input
              type="email"
              autoComplete="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />
          </label>
          <label>
            Password
            <input
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
            />
          </label>
          {error ? <p className="note">{error}</p> : null}
          <button className="btn" type="submit" disabled={pending}>
            {pending ? "Signing in…" : "Sign in"}
          </button>
          <p className="muted">
            No account yet? <Link href="/register">Create one</Link>
          </p>
        </div>
      </form>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={<main className="main">Loading…</main>}>
      <LoginForm />
    </Suspense>
  );
}
