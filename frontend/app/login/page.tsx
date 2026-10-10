"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import GoogleSignInButton from "@/components/GoogleSignInButton";

type Mode = "signin" | "signup";

export default function LoginPage() {
  const router = useRouter();
  const { user, loading, loginWithGoogleToken, loginWithPassword, registerWithPassword } = useAuth();

  const [config, setConfig] = useState<{ google_client_id: string; dev_mode: boolean } | null>(null);
  const [mode, setMode] = useState<Mode>("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [nextPath, setNextPath] = useState("/");

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setNextPath(params.get("next") || "/");
  }, []);

  useEffect(() => {
    api.authConfig().then(setConfig).catch(() => setConfig({ google_client_id: "", dev_mode: false }));
  }, []);

  useEffect(() => {
    if (!loading && user) router.replace(nextPath);
  }, [loading, user, router, nextPath]);

  const handleGoogle = async (accessToken: string) => {
    setBusy(true);
    setError(null);
    try {
      await loginWithGoogleToken(accessToken);
      router.replace(nextPath);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Google sign-in failed");
    } finally {
      setBusy(false);
    }
  };

  const handlePassword = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    const cleanEmail = email.trim();
    if (!cleanEmail || !cleanEmail.includes("@")) {
      setError("Enter a valid email address.");
      return;
    }
    if (mode === "signup") {
      if (password.length < 8) {
        setError("Password must be at least 8 characters.");
        return;
      }
      if (password !== confirm) {
        setError("Passwords do not match.");
        return;
      }
    }
    setBusy(true);
    try {
      if (mode === "signup") {
        await registerWithPassword(cleanEmail, password);
      } else {
        await loginWithPassword(cleanEmail, password);
      }
      router.replace(nextPath);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign-in failed");
    } finally {
      setBusy(false);
    }
  };

  const switchMode = () => {
    setMode((m) => (m === "signin" ? "signup" : "signin"));
    setError(null);
    setPassword("");
    setConfirm("");
  };

  const isSignup = mode === "signup";

  return (
    <div className="flex min-h-screen items-center justify-center px-4 py-10">
      <div className="w-full max-w-md">
        <div className="mb-8 flex flex-col items-center text-center">
          <div className="mb-6 flex h-14 w-14 items-center justify-center rounded-2xl border border-white/10 bg-gradient-to-b from-surface to-surface-2 shadow-inner">
            <svg viewBox="0 0 24 24" className="h-7 w-7 text-foreground" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <circle cx="12" cy="5" r="2.4" />
              <circle cx="5" cy="18" r="2.4" />
              <circle cx="19" cy="18" r="2.4" />
              <path d="M12 7.4 6.6 15.9M12 7.4l5.4 8.5M7.4 18h9.2" />
            </svg>
          </div>
          <h1 className="text-xl font-semibold tracking-tight">AI Digital Twin</h1>
          <p className="mt-1 text-sm text-muted">
            Simulate pricing, marketing and staffing decisions before you spend.
          </p>
        </div>

        <div className="card p-8 shadow-2xl shadow-black/60 relative overflow-hidden ring-1 ring-white/5">
          <div className="absolute inset-0 bg-gradient-to-b from-white/[0.04] to-transparent pointer-events-none" />
          <div className="relative z-10">
          {error && (
            <div
              className="mb-4 rounded-lg border px-3 py-2 text-sm"
              style={{ background: "var(--bad-soft)", color: "var(--bad)", borderColor: "rgba(248,113,113,0.25)" }}
            >
              {error}
            </div>
          )}

          {config === null && <p className="text-center text-xs text-muted">Loading…</p>}

          {config !== null && (
            <>
              {config.google_client_id && (
                <div className="mb-5 flex flex-col items-center gap-4">
                  <GoogleSignInButton clientId={config.google_client_id} onToken={handleGoogle} />
                  {busy && <span className="text-xs text-muted">Signing in…</span>}
                  <div className="flex w-full items-center gap-3 text-[11px] uppercase tracking-wide text-muted">
                    <span className="h-px flex-1 bg-border" />
                    or continue with email
                    <span className="h-px flex-1 bg-border" />
                  </div>
                </div>
              )}

              <form onSubmit={handlePassword} className="flex flex-col gap-3">
                <label htmlFor="email" className="text-xs font-medium text-muted">
                  Email
                </label>
                <input
                  id="email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="input"
                  autoComplete="email"
                  required
                />

                <label htmlFor="password" className="text-xs font-medium text-muted">
                  Password
                </label>
                <input
                  id="password"
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={isSignup ? "Create a password (min 8 characters)" : "Your password"}
                  className="input"
                  autoComplete={isSignup ? "new-password" : "current-password"}
                  required
                />

                {isSignup && (
                  <>
                    <label htmlFor="confirm" className="text-xs font-medium text-muted">
                      Confirm password
                    </label>
                    <input
                      id="confirm"
                      type="password"
                      value={confirm}
                      onChange={(e) => setConfirm(e.target.value)}
                      placeholder="Re-enter your password"
                      className="input"
                      autoComplete="new-password"
                      required
                    />
                  </>
                )}

                <button
                  type="submit"
                  className="btn btn-primary mt-1 w-full py-2.5"
                  disabled={busy || !config}
                >
                  {busy ? "Please wait…" : isSignup ? "Create account" : "Sign in"}
                </button>
              </form>

              <p className="mt-4 text-center text-xs text-muted">
                {isSignup ? "Already have an account?" : "New to AI Digital Twin?"}{" "}
                <button type="button" onClick={switchMode} className="text-accent hover:underline">
                  {isSignup ? "Sign in" : "Create an account"}
                </button>
              </p>
            </>
          )}
          </div>
        </div>

        <p className="mt-4 text-center text-[11px] text-muted">
          New accounts start with a free trial. No credit card required up front.
        </p>
      </div>
    </div>
  );
}
