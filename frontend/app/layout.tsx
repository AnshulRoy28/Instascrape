import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Startup Activity Tracker | AI Insights Monitor",
  description: "Monitor and track startup activities, product launches, events, and hiring campaigns using AI-generated summaries.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
