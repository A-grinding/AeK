import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = { title: "AeK v1.0 — Critical Minerals Research Intelligence", description: "India-focused critical minerals research intelligence workspace" };
export default function RootLayout({children}:{children:React.ReactNode}) { return <html lang="en"><body>{children}</body></html>; }
