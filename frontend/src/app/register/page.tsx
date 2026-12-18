"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Brand } from "@/components/brand";
import { ThemeToggle } from "@/components/theme-toggle";
import { useAuth } from "@/components/auth-provider";
import { ApiError, api } from "@/lib/api";

export default function RegisterPage() {
  const { signIn } = useAuth();
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function onSubmit(event: React.FormEvent) {
    event.preventDefault();
    setPending(true);
    setError(null);
    try {
      const result = await api.register(name, email, password);
      signIn(result.token, result.user);
      router.replace("/sites");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't create the account.");
      setPending(false);
    }
  }

  return (
    <div className="auth-screen">
      <ThemeToggle />
      <form className="auth-card" onSubmit={(event) => void onSubmit(event)}>
        <Brand />
        <h1>Create an account</h1>
        <p className="lede">Load the sample site if you want to try the widget before crawling a real one.</p>
        <div className="form">
          <label>
            Name
            <input value={name} onChange={(event) => setName(event.target.value)} required />
          </label>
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
              autoComplete="new-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              minLength={8}
              required
            />
          </label>
          {error ? <p className="note">{error}</p> : null}
          <button className="btn" type="submit" disabled={pending}>
            {pending ? "Creating…" : "Create account"}
          </button>
          <p className="muted">
            Already registered? <Link href="/login">Sign in</Link>
          </p>
        </div>
      </form>
    </div>
  );
}
