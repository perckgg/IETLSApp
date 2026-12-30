"use client";

import React, { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { supabase } from "@/lib/supabase";
import { Sparkles, Loader2, ArrowRight } from "lucide-react";
import { useAuth } from "@/lib/api/auth";

type AuthMode = "login" | "signup" | "forgot" | "reset";

export default function LoginPage() {
  const router = useRouter();
  const { user, loading: authLoading } = useAuth();
  const [mode, setMode] = useState<AuthMode>("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    if (params.get("mode") === "reset") {
      setMode("reset");
    }
    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((event) => {
      if (event === "PASSWORD_RECOVERY") {
        setMode("reset");
      }
    });
    return () => subscription.unsubscribe();
  }, []);

  useEffect(() => {
    if (user && !authLoading && mode !== "reset") {
      router.push("/");
    }
  }, [user, authLoading, mode, router]);

  if (authLoading || (user && mode !== "reset")) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background">
        <Loader2 className="size-8 animate-spin text-primary" />
      </div>
    );
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setMessage(null);

    try {
      if (mode === "login") {
        const { error } = await supabase.auth.signInWithPassword({
          email,
          password,
        });
        if (error) throw error;
        router.push("/");
      } else if (mode === "signup") {
        const { error } = await supabase.auth.signUp({
          email,
          password,
          options: {
            emailRedirectTo: `${window.location.origin}/login`,
            data: {
              display_name: displayName || "Personal Learner",
            },
          },
        });
        if (error) throw error;
        setMessage({
          type: "success",
          text: "Registration successful! Please check your email for the confirmation link.",
        });
      } else if (mode === "forgot") {
        const { error } = await supabase.auth.resetPasswordForEmail(email, {
          redirectTo: `${window.location.origin}/login?mode=reset`,
        });
        if (error) throw error;
        setMessage({
          type: "success",
          text: "Password reset link sent! Please check your email inbox.",
        });
      } else if (mode === "reset") {
        if (password.length < 6) {
          throw new Error("Password must be at least 6 characters.");
        }
        if (password !== confirmPassword) {
          throw new Error("Passwords do not match.");
        }
        const { error } = await supabase.auth.updateUser({ password });
        if (error) throw error;
        setMessage({
          type: "success",
          text: "Password updated! Redirecting to your workspace...",
        });
        window.setTimeout(() => {
          router.push("/");
        }, 1000);
      }
    } catch (err: unknown) {
      const error = err as Error;
      setMessage({
        type: "error",
        text: error.message || "An unexpected error occurred.",
      });
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleLogin = async () => {
    setLoading(true);
    setMessage(null);
    try {
      const { error } = await supabase.auth.signInWithOAuth({
        provider: "google",
        options: {
          redirectTo: `${window.location.origin}/`,
        },
      });
      if (error) throw error;
    } catch (err: unknown) {
      const error = err as Error;
      setMessage({
        type: "error",
        text: error.message || "An unexpected error occurred during Google authentication.",
      });
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4 py-12 sm:px-6 lg:px-8">
      <div className="w-full max-w-md space-y-8 rounded-xl border border-border bg-card p-8 shadow-xl">
        <div className="text-center">
          <div className="mx-auto flex size-12 items-center justify-center rounded-xl bg-primary text-primary-foreground shadow-md">
            <Sparkles className="size-6" />
          </div>
          <h2 className="mt-6 text-3xl font-extrabold tracking-tight text-foreground">
            {mode === "login"
              ? "Welcome to IELTS Coach"
              : mode === "signup"
                ? "Create your account"
                : mode === "reset"
                  ? "Set a new password"
                  : "Reset your password"}
          </h2>
          <p className="mt-2 text-sm text-muted-foreground">
            {mode === "login"
              ? "Sign in to resume your learning journey"
              : mode === "signup"
                ? "Start saving vocabulary & tracking your progress"
                : mode === "reset"
                  ? "Enter your new password below"
                  : "Enter your email address to receive a recovery link"}
          </p>
        </div>

        {message && (
          <div
            className={`rounded-md p-4 text-sm font-semibold border ${
              message.type === "success"
                ? "bg-emerald-50 text-emerald-800 border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-300 dark:border-emerald-900/50"
                : "bg-red-50 text-red-800 border-red-200 dark:bg-red-950/40 dark:text-red-300 dark:border-red-900/50"
            }`}
          >
            {message.text}
          </div>
        )}

        <form className="mt-8 space-y-6" onSubmit={handleSubmit}>
          <div className="-space-y-px rounded-md shadow-sm">
            {mode === "signup" && (
              <div className="mb-4">
                <label className="block text-sm font-semibold text-foreground mb-2">Display Name</label>
                <input
                  type="text"
                  required
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder="John Doe"
                  className="w-full rounded-md border border-input bg-background px-3 py-2.5 text-sm text-foreground outline-none ring-primary focus:ring-2"
                />
              </div>
            )}

            {mode !== "reset" && (
              <div className="mb-4">
                <label className="block text-sm font-semibold text-foreground mb-2">Email Address</label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@example.com"
                  className="w-full rounded-md border border-input bg-background px-3 py-2.5 text-sm text-foreground outline-none ring-primary focus:ring-2"
                />
              </div>
            )}

            {mode !== "forgot" && (
              <div className="mb-4">
                <label className="block text-sm font-semibold text-foreground mb-2">
                  {mode === "reset" ? "New Password" : "Password"}
                </label>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full rounded-md border border-input bg-background px-3 py-2.5 text-sm text-foreground outline-none ring-primary focus:ring-2"
                />
              </div>
            )}

            {mode === "reset" && (
              <div className="mb-4">
                <label className="block text-sm font-semibold text-foreground mb-2">Confirm New Password</label>
                <input
                  type="password"
                  required
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full rounded-md border border-input bg-background px-3 py-2.5 text-sm text-foreground outline-none ring-primary focus:ring-2"
                />
              </div>
            )}
          </div>

          {mode === "login" && (
            <div className="flex items-center justify-between text-sm">
              <button
                type="button"
                onClick={() => setMode("forgot")}
                className="font-semibold text-primary hover:underline"
              >
                Forgot your password?
              </button>
            </div>
          )}

          <div>
            <button
              type="submit"
              disabled={loading}
              className="group relative flex w-full justify-center rounded-md bg-primary px-4 py-3 text-sm font-semibold text-primary-foreground shadow-sm hover:opacity-95 outline-none focus:ring-2 focus:ring-primary focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {loading ? (
                <Loader2 className="mr-2 size-5 animate-spin" />
              ) : (
                <span className="flex items-center gap-1">
                  {mode === "login"
                    ? "Sign In"
                    : mode === "signup"
                      ? "Register"
                      : mode === "reset"
                        ? "Update Password"
                        : "Send Reset Link"}
                  <ArrowRight className="size-4 group-hover:translate-x-1 transition-transform" />
                </span>
              )}
            </button>
          </div>
        </form>

        {(mode === "login" || mode === "signup") && (
          <>
            <div className="relative my-6">
              <div className="absolute inset-0 flex items-center">
                <div className="w-full border-t border-border"></div>
              </div>
              <div className="relative flex justify-center text-xs uppercase">
                <span className="bg-card px-2 text-muted-foreground">Or continue with</span>
              </div>
            </div>

            <button
              type="button"
              onClick={handleGoogleLogin}
              disabled={loading}
              className="flex w-full items-center justify-center gap-3 rounded-md border border-border bg-background px-4 py-2.5 text-sm font-semibold text-foreground shadow-sm hover:bg-muted outline-none focus:ring-2 focus:ring-primary focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <svg className="h-5 w-5" viewBox="0 0 24 24">
                <path
                  fill="#EA4335"
                  d="M5.266 9.765A7.077 7.077 0 0 1 12 4.909c1.69 0 3.218.6 4.418 1.582L19.91 3C17.782 1.145 15.055 0 12 0 7.37 0 3.373 2.673 1.455 6.555l3.81 3.21Z"
                />
                <path
                  fill="#4285F4"
                  d="M23.49 12.275c0-.825-.075-1.62-.21-2.385H12v4.51h6.46c-.28 1.48-1.11 2.73-2.36 3.57v2.96h3.81c2.23-2.05 3.58-5.07 3.58-8.655Z"
                />
                <path
                  fill="#FBBC05"
                  d="M5.266 14.235A7.077 7.077 0 0 1 4.9 12c0-.795.137-1.56.366-2.265L1.455 6.52A11.933 11.933 0 0 0 0 12c0 2.02.5 3.92 1.4 5.61l3.866-3.375Z"
                />
                <path
                  fill="#34A853"
                  d="M12 24c3.24 0 5.97-1.07 7.96-2.91l-3.81-2.96c-1.05.7-2.4 1.12-4.15 1.12-3.218 0-5.945-2.173-6.915-5.1H1.285v3.18C3.203 21.327 7.218 24 12 24Z"
                />
              </svg>
              Sign in with Google
            </button>
          </>
        )}

        <div className="border-t border-border pt-6 text-center text-sm">
          {mode === "login" ? (
            <p className="text-muted-foreground">
              Don&apos;t have an account?{" "}
              <button
                type="button"
                onClick={() => {
                  setMode("signup");
                  setMessage(null);
                }}
                className="font-semibold text-primary hover:underline"
              >
                Sign up for free
              </button>
            </p>
          ) : mode === "signup" ? (
            <p className="text-muted-foreground">
              Already have an account?{" "}
              <button
                type="button"
                onClick={() => {
                  setMode("login");
                  setMessage(null);
                }}
                className="font-semibold text-primary hover:underline"
              >
                Sign in
              </button>
            </p>
          ) : (
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setMessage(null);
              }}
              className="font-semibold text-primary hover:underline"
            >
              Back to login
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
