import "./globals.css";
import type { Metadata } from "next";
import type { ReactNode } from "react";
import { Atkinson_Hyperlegible, Bricolage_Grotesque } from "next/font/google";

const font = Atkinson_Hyperlegible({ subsets: ["latin"], weight: ["400", "700"] });
const display = Bricolage_Grotesque({ subsets: ["latin"], variable: "--display" });

export const metadata: Metadata = {
  title: "Academic Assistant",
  description: "Ask about your notes, grades and deadlines",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body className={`${font.className} ${display.variable}`}>{children}</body>
    </html>
  );
}
