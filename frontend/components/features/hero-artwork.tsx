"use client";

import dynamic from "next/dynamic";
import { useTheme } from "next-themes";
import { useEffect, useState } from "react";
import { useLanguage } from "@/lib/language";

type NavigatorWithConnection = Navigator & {
  connection?: { saveData?: boolean };
};

function StaticArtwork() {
  return (
    <div
      aria-hidden="true"
      className="hero-artwork-fallback"
      data-testid="hero-static-fallback"
    >
      <span className="hero-orbit hero-orbit-one" />
      <span className="hero-orbit hero-orbit-two" />
      <span className="hero-glass-shape" />
      <span className="hero-glass-shape hero-glass-shape-small" />
    </div>
  );
}

const HeroScene = dynamic(
  () => import("@/components/features/hero-scene"),
  { ssr: false, loading: StaticArtwork },
);

export function HeroArtwork() {
  const { resolvedTheme } = useTheme();
  const { lowBandwidth, reducedMotion } = useLanguage();
  const [motionPreference, setMotionPreference] = useState<"unknown" | "reduce" | "full">("unknown");
  const [supportsScene, setSupportsScene] = useState(false);

  useEffect(() => {
    const motionQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
    const updatePreferences = () => {
      setMotionPreference(motionQuery.matches ? "reduce" : "full");
      const network = navigator as NavigatorWithConnection;
      const lowEnd =
        window.matchMedia("(max-width: 720px)").matches ||
        navigator.hardwareConcurrency <= 2 ||
        ("deviceMemory" in navigator && Number(navigator.deviceMemory) <= 2) ||
        Boolean(network.connection?.saveData);
      setSupportsScene(!lowEnd);
    };

    updatePreferences();
    motionQuery.addEventListener("change", updatePreferences);
    window.addEventListener("resize", updatePreferences);
    return () => {
      motionQuery.removeEventListener("change", updatePreferences);
      window.removeEventListener("resize", updatePreferences);
    };
  }, []);

  const canAnimate = motionPreference === "full" && supportsScene && !reducedMotion && !lowBandwidth;

  return (
    <div className="hero-artwork" aria-hidden="true">
      <StaticArtwork />
      {canAnimate && <HeroScene theme={resolvedTheme === "dark" ? "dark" : "light"} />}
    </div>
  );
}
