import type { Metadata } from "next";
import { Manrope, Newsreader } from "next/font/google";
import { AppShell } from "@/components/app-shell";
import { QueryProvider } from "@/components/query-provider";
import { AuthProvider } from "@/lib/api/auth";
import "./globals.css";

const manrope = Manrope({
  subsets: ["latin"],
  variable: "--font-manrope",
});

const newsreader = Newsreader({
  subsets: ["latin", "latin-ext"],
  variable: "--font-reader-serif",
});

export const metadata: Metadata = {
  title: "LinguistNews",
  description: "IELTS Reading Coach",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className={`${manrope.variable} ${newsreader.variable} font-sans`}>
        <QueryProvider>
          <AuthProvider>
            <AppShell>{children}</AppShell>
          </AuthProvider>
        </QueryProvider>
      </body>
    </html>
  );
}
