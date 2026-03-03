import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import Link from "next/link";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "EquiHealth - Equipment Health Monitor",
  description: "AI-powered equipment health monitoring and predictive maintenance",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body
        className={`${geistSans.variable} ${geistMono.variable} antialiased`}
      >
        <header className="border-b border-border bg-bg-secondary">
          <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-3">
            <Link href="/" className="flex items-center gap-2">
              <span className="text-xl font-bold text-text-primary">
                EquiHealth
              </span>
              <span className="text-sm text-text-secondary">
                Equipment Health Monitor
              </span>
            </Link>
            <div className="flex items-center gap-2 rounded-full bg-bg-primary px-3 py-1 text-xs text-text-secondary">
              <span className="h-2 w-2 rounded-full bg-status-healthy" />
              AI: llama3.2
            </div>
          </div>
        </header>
        <main className="mx-auto max-w-6xl px-6 py-6">{children}</main>
      </body>
    </html>
  );
}
