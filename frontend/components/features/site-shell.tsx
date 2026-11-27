"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState, type ReactNode } from "react";
import {
  BookOpenText,
  Contrast,
  FileText,
  HeartHandshake,
  Home,
  Menu,
  MessageCircle,
  ShieldAlert,
  X,
} from "lucide-react";
import { useLanguage } from "@/lib/language";
import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/components/features/theme-toggle";
import { useAuth } from "@/lib/supabase/auth-provider";
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogOverlay,
  DialogPortal,
  DialogTitle,
} from "@/components/ui/dialog";

const navigation = [
  { href: "/", key: "home" as const, icon: Home },
  { href: "/assistant", key: "assistant" as const, icon: MessageCircle },
  { href: "/matters", key: "matters" as const, icon: BookOpenText },
  { href: "/documents", key: "documents" as const, icon: FileText },
  { href: "/legal-aid", key: "legalAid" as const, icon: HeartHandshake },
];

export function SiteShell({ children }: { children: ReactNode }) {
  const { locale, setLocale, highContrast, setHighContrast, t } = useLanguage();
  const { enabled: authEnabled, user, signOut } = useAuth();
  const [helpOpen, setHelpOpen] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [authError, setAuthError] = useState("");
  const pathname = usePathname();
  const handleSignOut = () => {
    setAuthError("");
    void signOut().catch(() => setAuthError(t("signOutError")));
  };

  return (
    <Dialog open={helpOpen} onOpenChange={setHelpOpen}>
      <>
      <a className="skip-link" href="#main-content">{t("skipContent")}</a>
      <header className="site-header">
        <div className="header-inner">
          <Link className="brand" href="/" aria-label={t("brand")}>
            <span className="brand-mark" aria-hidden="true">న్యా</span>
            <span><strong>{t("brand")}</strong><small>{t("tagline")}</small></span>
          </Link>
          <nav className="desktop-nav" aria-label={t("mainNavigation")}>
            {navigation.map(({ href, key }) => (
              <Link className={pathname === href ? "nav-link active" : "nav-link"} href={href} key={href}>
                {t(key)}
              </Link>
            ))}
          </nav>
          <div className="header-actions">
            <label className="language-control">
              <span className="sr-only">{t("language")}</span>
              <select aria-label={t("language")} value={locale} onChange={(event) => setLocale(event.target.value as "en" | "te")}>
                <option value="en">{t("english")}</option>
                <option value="te">{t("telugu")}</option>
              </select>
            </label>
            <ThemeToggle />
            {authEnabled && (user
              ? <Button className="auth-header-button" onClick={handleSignOut} variant="quiet">{t("signOut")}</Button>
              : <Link className="auth-header-link" href="/auth">{t("signIn")}</Link>)}
            <Button className="help-button" onClick={() => setHelpOpen(true)} variant="quiet">
              <ShieldAlert size={18} aria-hidden="true" /><span>{t("urgentHelp")}</span>
            </Button>
            <Button
              aria-pressed={highContrast}
              className="contrast-button"
              onClick={() => setHighContrast(!highContrast)}
              variant="quiet"
            >
              <Contrast size={18} aria-hidden="true" /><span>{t("highContrast")}</span>
            </Button>
            <Button
              aria-expanded={mobileOpen}
              aria-label={mobileOpen ? t("close") : t("openNavigation")}
              className="mobile-menu-button"
              onClick={() => setMobileOpen(!mobileOpen)}
              variant="quiet"
            >
              {mobileOpen ? <X size={21} /> : <Menu size={21} />}
            </Button>
          </div>
        </div>
        {authError && <p className="auth-error" role="alert">{authError}</p>}
        {mobileOpen && (
          <nav className="mobile-menu" aria-label={t("openNavigation")}>
            {navigation.map(({ href, key }) => (
              <Link href={href} key={href} onClick={() => setMobileOpen(false)}>{t(key)}</Link>
            ))}
            {authEnabled && (user
              ? <button className="mobile-help-link" onClick={() => { handleSignOut(); setMobileOpen(false); }} type="button">{t("signOut")}</button>
              : <Link href="/auth" onClick={() => setMobileOpen(false)}>{t("signIn")}</Link>)}
            <button
              aria-pressed={highContrast}
              className="mobile-help-link"
              onClick={() => setHighContrast(!highContrast)}
              type="button"
            >
              {t("highContrast")}
            </button>
            <button type="button" className="mobile-help-link" onClick={() => { setHelpOpen(true); setMobileOpen(false); }}>
              {t("urgentHelp")}
            </button>
          </nav>
        )}
      </header>
      <main id="main-content" className="main-content">{children}</main>
      <footer className="site-footer">
        <div className="footer-inner">
          <p>{t("disclaimer")}</p>
          <nav aria-label={t("footerNavigation")}>
            <Link href="/settings">{t("footerPrivacy")}</Link>
            <Link href="/sources">{t("footerSources")}</Link>
            <Link href="/disclaimer">{t("disclaimerTitle")}</Link>
          </nav>
        </div>
      </footer>
      <nav className="mobile-tabs" aria-label={t("quickNavigation")}>
        {navigation.filter(({ href }) => ["/", "/assistant", "/matters", "/legal-aid"].includes(href)).map(({ href, key, icon: Icon }) => (
          <Link aria-current={pathname === href ? "page" : undefined} href={href} key={href}>
            <Icon size={19} aria-hidden="true" /><span>{t(key)}</span>
          </Link>
        ))}
      </nav>
      <DialogPortal>
        <DialogOverlay className="dialog-backdrop" />
        <DialogContent aria-describedby="help-description" className="help-dialog">
          <div className="dialog-heading">
            <DialogTitle asChild><h2>{t("urgentHelp")}</h2></DialogTitle>
            <DialogClose asChild>
              <Button aria-label={t("close")} variant="quiet"><X size={20} /></Button>
            </DialogClose>
          </div>
          <DialogDescription asChild><p id="help-description">{t("helpNote")}</p></DialogDescription>
          <a className="button button-secondary" href="https://nalsa.gov.in/" rel="noreferrer" target="_blank">
            {t("nalsa")} <span aria-hidden="true">↗</span>
          </a>
          <DialogClose asChild><Link className="text-link" href="/legal-aid">{t("legalAid")}</Link></DialogClose>
        </DialogContent>
      </DialogPortal>
      </>
    </Dialog>
  );
}
