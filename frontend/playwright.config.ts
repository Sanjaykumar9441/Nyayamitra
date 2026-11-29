import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  use: {
    baseURL: "http://127.0.0.1:3001",
    ...devices["Desktop Chrome"],
  },
  webServer: [
    {
      command: ".venv\\Scripts\\python.exe -m uvicorn e2e_app:app --app-dir tests --host 127.0.0.1 --port 8000",
      cwd: "..\\backend",
      env: {
        FRONTEND_URL: "http://127.0.0.1:3001",
        SUPABASE_URL: "https://test-project.supabase.invalid",
        NEXT_PUBLIC_SUPABASE_ANON_KEY: "test-public-key",
        SUPABASE_SERVICE_ROLE_KEY: "test-service-role-key",
        LLM_PROVIDER: "mock",
        RATE_LIMIT_PER_MINUTE: "1000",
      },
      url: "http://127.0.0.1:8000/health",
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
    },
    {
      command: "npm run dev -- --hostname 127.0.0.1 --port 3001",
      cwd: ".",
      env: {
        NEXT_PUBLIC_SUPABASE_URL: "http://127.0.0.1:8000",
        NEXT_PUBLIC_SUPABASE_ANON_KEY: "test-public-key",
        NEXT_PUBLIC_API_BASE_URL: "http://127.0.0.1:8000/api/v1",
      },
      url: "http://127.0.0.1:3001",
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
    },
  ],
});
