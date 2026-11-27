import type { Metadata } from "next";
import "@fontsource-variable/inter";
import "@fontsource-variable/noto-sans-telugu";
import { SiteShell } from "@/components/features/site-shell";
import { LanguageProvider } from "@/lib/language";
import { ThemeProvider } from "@/components/features/theme-provider";
import { AuthProvider } from "@/lib/supabase/auth-provider";
import "./globals.css";

export const metadata: Metadata = {
  title: "NyayaMitra AI — Your rights. Your language. Your justice.",
  description: "A multilingual legal-information and action-navigation demo.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body>
        <ThemeProvider>
          <LanguageProvider>
            <AuthProvider>
              <SiteShell>{children}</SiteShell>
            </AuthProvider>
          </LanguageProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
