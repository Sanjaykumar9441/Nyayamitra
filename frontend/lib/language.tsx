"use client";

import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import english from "@/messages/en.json";
import telugu from "@/messages/te.json";

export type Locale = "en" | "te";
export type TextSize = "standard" | "large" | "extra-large";
type MessageKey = keyof typeof english;
type LanguageContextValue = {
  locale: Locale;
  setLocale: (locale: Locale) => void;
  highContrast: boolean;
  setHighContrast: (enabled: boolean) => void;
  textSize: TextSize;
  setTextSize: (size: TextSize) => void;
  reducedMotion: boolean;
  setReducedMotion: (enabled: boolean) => void;
  lowBandwidth: boolean;
  setLowBandwidth: (enabled: boolean) => void;
  t: (key: MessageKey) => string;
};

const dictionaries = { en: english, te: telugu } as const;
const LanguageContext = createContext<LanguageContextValue | null>(null);

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [locale, setLocaleState] = useState<Locale>("en");
  const [highContrast, setHighContrastState] = useState(false);
  const [textSize, setTextSizeState] = useState<TextSize>("standard");
  const [reducedMotion, setReducedMotionState] = useState(false);
  const [lowBandwidth, setLowBandwidthState] = useState(false);

  useEffect(() => {
    const saved = window.localStorage.getItem("nyayamitra-language");
    if (saved === "en" || saved === "te") setLocaleState(saved);
  }, []);

  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);

  useEffect(() => {
    const saved = window.localStorage.getItem("nyayamitra-high-contrast");
    setHighContrastState(saved === "true");
  }, []);

  useEffect(() => {
    const savedTextSize = window.localStorage.getItem("nyayamitra-text-size");
    if (savedTextSize === "standard" || savedTextSize === "large" || savedTextSize === "extra-large") {
      setTextSizeState(savedTextSize);
    }
    setReducedMotionState(window.localStorage.getItem("nyayamitra-reduced-motion") === "true");
    setLowBandwidthState(window.localStorage.getItem("nyayamitra-low-bandwidth") === "true");
  }, []);

  useEffect(() => {
    document.documentElement.classList.toggle("high-contrast", highContrast);
  }, [highContrast]);

  useEffect(() => {
    document.documentElement.dataset.textSize = textSize;
    document.documentElement.dataset.reducedMotion = String(reducedMotion);
    document.documentElement.dataset.lowBandwidth = String(lowBandwidth);
  }, [lowBandwidth, reducedMotion, textSize]);

  const value = useMemo<LanguageContextValue>(
    () => ({
      locale,
      setLocale: (nextLocale) => {
        window.localStorage.setItem("nyayamitra-language", nextLocale);
        setLocaleState(nextLocale);
      },
      highContrast,
      setHighContrast: (enabled) => {
        window.localStorage.setItem("nyayamitra-high-contrast", String(enabled));
        setHighContrastState(enabled);
      },
      textSize,
      setTextSize: (size) => {
        window.localStorage.setItem("nyayamitra-text-size", size);
        setTextSizeState(size);
      },
      reducedMotion,
      setReducedMotion: (enabled) => {
        window.localStorage.setItem("nyayamitra-reduced-motion", String(enabled));
        setReducedMotionState(enabled);
      },
      lowBandwidth,
      setLowBandwidth: (enabled) => {
        window.localStorage.setItem("nyayamitra-low-bandwidth", String(enabled));
        setLowBandwidthState(enabled);
      },
      t: (key) => dictionaries[locale][key],
    }),
    [highContrast, locale, lowBandwidth, reducedMotion, textSize],
  );

  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>;
}

export function useLanguage() {
  const context = useContext(LanguageContext);
  if (!context) throw new Error("useLanguage must be used inside LanguageProvider");
  return context;
}
