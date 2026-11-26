import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        primary: "var(--primary)",
        accent: "var(--accent)",
        background: "var(--background)",
        surface: "var(--surface)",
        foreground: "var(--text)",
        muted: "var(--muted)",
        border: "var(--border)",
        danger: "var(--danger)",
      },
      borderRadius: { card: "12px", control: "8px" },
    },
  },
  plugins: [],
};

export default config;
