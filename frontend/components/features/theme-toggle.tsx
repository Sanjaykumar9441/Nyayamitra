"use client";

import { Monitor, Moon, Sun } from "lucide-react";
import { useTheme } from "next-themes";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";

const modes = ["system", "light", "dark"] as const;

export function ThemeToggle() {
  const { theme, setTheme } = useTheme();
  const [mounted, setMounted] = useState(false);

  useEffect(() => setMounted(true), []);

  const currentTheme = mounted ? theme ?? "system" : "system";
  const Icon = !mounted || currentTheme === "system"
    ? Monitor
    : currentTheme === "dark"
      ? Moon
      : Sun;

  function cycleTheme() {
    const currentIndex = modes.indexOf(currentTheme as (typeof modes)[number]);
    setTheme(modes[(currentIndex + 1) % modes.length]);
  }

  return (
    <Button
      aria-label={`Theme: ${currentTheme}`}
      className="theme-toggle"
      onClick={cycleTheme}
      title={`Theme: ${currentTheme}`}
      type="button"
      variant="quiet"
    >
      <Icon aria-hidden="true" size={19} />
    </Button>
  );
}
