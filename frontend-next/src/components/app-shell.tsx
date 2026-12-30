"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BarChart3,
  BookOpen,
  Bot,
  BookMarked,
  GraduationCap,
  Settings,
  Sparkles,
  SquareStack,
  LogOut,
  Loader2,
  Moon,
  Sun,
} from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { cn } from "@/lib/utils";
import { useAuth } from "@/lib/api/auth";
import { runtimeApiClient } from "@/lib/api/runtime";

const primaryNav = [
  { href: "/", label: "Dashboard", icon: BarChart3 },
  { href: "/read", label: "Read", icon: BookOpen },
  { href: "/vocabulary", label: "Vocabulary", icon: BookMarked },
  { href: "/review", label: "Flashcards", icon: SquareStack },
  { href: "/ai-tools", label: "AI Tools", icon: Bot },
  { href: "/settings", label: "Settings", icon: Settings },
];

const THEME_STORAGE_KEY = "linguistnews.theme";

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, loading, signOut } = useAuth();
  const [darkMode, setDarkMode] = useState(false);
  const isAuthRoute = pathname === "/login" || pathname === "/signup" || pathname === "/forgot-password";

  const profileQuery = useQuery({
    queryKey: ["profile"],
    queryFn: () => runtimeApiClient().getProfile(),
    enabled: Boolean(user) && !isAuthRoute,
    staleTime: 60_000,
    retry: 1,
  });

  const profile = profileQuery.data;
  const navItems =
    profile?.role === "teacher"
      ? [
          ...primaryNav.slice(0, 5),
          { href: "/teacher", label: "Classroom", icon: GraduationCap },
          primaryNav[5],
        ]
      : primaryNav;

  useEffect(() => {
    const storedTheme = window.localStorage.getItem(THEME_STORAGE_KEY);
    const isDark = storedTheme === "dark";
    setDarkMode(isDark);
    document.documentElement.classList.toggle("dark", isDark);
  }, []);

  const toggleTheme = () => {
    setDarkMode((prev) => {
      const next = !prev;
      window.localStorage.setItem(THEME_STORAGE_KEY, next ? "dark" : "light");
      document.documentElement.classList.toggle("dark", next);
      return next;
    });
  };

  useEffect(() => {
    if (!loading && !user && !isAuthRoute) {
      router.push("/login");
    }
  }, [user, loading, isAuthRoute, router]);

  if (isAuthRoute) {
    return <div className="min-h-screen bg-background">{children}</div>;
  }

  if (loading && !isAuthRoute) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background">
        <Loader2 className="size-8 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      <aside className="fixed inset-y-0 left-0 z-20 hidden w-64 border-r bg-[#eef4ef] px-4 py-6 dark:bg-card lg:block">
        <div className="flex items-center justify-between gap-2 px-2">
          <Link href="/" className="flex items-center gap-3 text-primary">
            <span className="flex size-10 items-center justify-center rounded-md bg-primary text-primary-foreground">
              <Sparkles className="size-5" aria-hidden="true" />
            </span>
            <span className="text-xl font-extrabold">LinguistNews</span>
          </Link>
          <button
            type="button"
            onClick={toggleTheme}
            aria-label={darkMode ? "Switch to light mode" : "Switch to dark mode"}
            title={darkMode ? "Light mode" : "Dark mode"}
            className="flex size-9 items-center justify-center rounded-md border border-border/70 bg-background/70 text-foreground transition hover:bg-background"
          >
            {darkMode ? <Sun className="size-4" /> : <Moon className="size-4" />}
          </button>
        </div>

        <div className="mt-7 rounded-md border border-[#c7d8cf] bg-white/60 p-4 dark:border-border dark:bg-muted/40">
          <p className="text-xs font-semibold uppercase text-muted-foreground">
            {profile?.role === "teacher" ? "Classroom Mode" : "Study Target"}
          </p>
          <p className="mt-1 text-sm font-semibold text-foreground">
            {profile
              ? `Target Band ${profile.target_band}${profile.current_band ? ` · Now ${profile.current_band}` : ""}`
              : "Target Band 8.5"}
          </p>
        </div>

        <nav className="mt-7 space-y-2">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active =
              item.href === "/" ? pathname === item.href : pathname.startsWith(item.href);

            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "flex min-h-11 items-center gap-3 rounded-md px-3 text-sm font-semibold text-foreground transition hover:bg-white/70 dark:hover:bg-muted/60",
                  active && "bg-[#d9ebe2] text-primary dark:bg-secondary",
                )}
              >
                <Icon className="size-4" aria-hidden="true" />
                {item.label}
              </Link>
            );
          })}
        </nav>

        {user ? (
          <div className="absolute bottom-6 left-4 right-4 space-y-3">
            <div className="rounded-md border border-[#c7d8cf] bg-white/40 p-3 text-xs dark:border-border dark:bg-muted/40">
              <span className="block font-semibold truncate text-foreground">{user.user_metadata?.display_name || user.email}</span>
              <span className="block text-muted-foreground truncate">{user.email}</span>
            </div>
            <button
              onClick={() => void signOut()}
              className="flex min-h-11 w-full items-center gap-3 rounded-md px-3 text-sm font-semibold text-red-700 transition hover:bg-red-50 dark:text-red-400 dark:hover:bg-red-950/30"
            >
              <LogOut className="size-4" aria-hidden="true" />
              Sign Out
            </button>
          </div>
        ) : (
          <div className="absolute bottom-6 left-4 right-4">
            <Link
              href="/login"
              className="flex min-h-11 w-full items-center justify-center gap-2 rounded-md bg-primary px-3 text-sm font-semibold text-primary-foreground shadow-sm transition hover:opacity-90"
            >
              Sign In
            </Link>
          </div>
        )}

      </aside>

      <div className="lg:pl-64">
        <header className="sticky top-0 z-10 border-b bg-background/92 px-4 py-3 backdrop-blur lg:hidden">
          <div className="flex items-center justify-between gap-3">
            <Link href="/" className="text-lg font-extrabold text-primary">
              LinguistNews
            </Link>
            <nav className="flex items-center gap-1">
              {navItems.map((item) => {
                const Icon = item.icon;
                const active =
                  item.href === "/" ? pathname === item.href : pathname.startsWith(item.href);

                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    className={cn(
                      "flex size-10 items-center justify-center rounded-md text-muted-foreground",
                      active && "bg-secondary text-primary",
                    )}
                    title={item.label}
                  >
                    <Icon className="size-4" aria-hidden="true" />
                  </Link>
                );
              })}
              <button
                type="button"
                onClick={toggleTheme}
                aria-label={darkMode ? "Switch to light mode" : "Switch to dark mode"}
                title={darkMode ? "Light mode" : "Dark mode"}
                className="flex size-10 items-center justify-center rounded-md text-muted-foreground hover:bg-muted"
              >
                {darkMode ? <Sun className="size-4" /> : <Moon className="size-4" />}
              </button>
            </nav>
          </div>
        </header>

        <main className="mx-auto min-h-screen w-full max-w-7xl px-5 py-8 sm:px-8 lg:px-10 lg:py-9">
          {children}
        </main>
      </div>
    </div>
  );
}
