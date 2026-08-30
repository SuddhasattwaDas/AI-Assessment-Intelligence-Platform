import type { Metadata } from "next";
import "./globals.css";
import { Toaster } from "react-hot-toast";

export const metadata: Metadata = {
  title: "Veda AI - Assessment Intelligence",
  description: "AI-powered assessment extraction, answer mapping, and grading platform",
  keywords: ["assessment", "grading", "AI", "education", "OCR", "handwriting recognition"],
  authors: [{ name: "Veda AI" }],
  openGraph: {
    title: "Veda AI - Assessment Intelligence",
    description: "AI-powered assessment extraction, answer mapping, and grading platform",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="font-sans antialiased">
      <body className="min-h-screen bg-zinc-50">
        {children}
        <Toaster
          position="bottom-right"
          toastOptions={{
            duration: 4000,
            style: {
              background: "#fff",
              border: "1px solid #e4e4e7",
              borderRadius: "1rem",
              padding: "1rem 1.5rem",
              boxShadow: "0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1)",
            },
            success: {
              iconTheme: {
                primary: "#16a34a",
                secondary: "#fff",
              },
            },
            error: {
              iconTheme: {
                primary: "#ef4444",
                secondary: "#fff",
              },
            },
          }}
        />
      </body>
    </html>
  );
}