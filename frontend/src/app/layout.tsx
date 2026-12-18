import type { Metadata } from "next";
import { Instrument_Sans } from "next/font/google";

import { AuthProvider } from "@/components/auth-provider";
import { themeBoot } from "@/lib/theme";

import "./globals.css";

const sans = Instrument_Sans({
  subsets: ["latin"],
  variable: "--font-sans",
});

export const metadata: Metadata = {
  title: "Website Chatbot",
  description: "Crawl a public site and answer questions from those pages.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={sans.variable} suppressHydrationWarning>
      <body>
        <script dangerouslySetInnerHTML={{ __html: themeBoot }} />
        <AuthProvider>{children}</AuthProvider>
      </body>
    </html>
  );
}
