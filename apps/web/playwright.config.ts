import { defineConfig, devices } from "@playwright/test";

const apiCommand = process.platform === "win32"
  ? "venv\\Scripts\\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000"
  : "python -m uvicorn main:app --host 127.0.0.1 --port 8000";

export default defineConfig({
  testDir: "./e2e",
  timeout: 90_000,
  expect: { timeout: 20_000 },
  fullyParallel: false,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? "github" : "list",
  use: {
    baseURL: "http://localhost:3001",
    trace: "on-first-retry",
    ...devices["Desktop Chrome"],
  },
  webServer: [
    {
      command: apiCommand,
      cwd: "../api",
      url: "http://127.0.0.1:8000/health",
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
      env: {
        PERSISTENCE: "file",
        SENTINEL_EMBEDDED: "false",
        RATE_LIMIT_ENABLED: "false",
        JWT_SECRET: "test-secret-value",
        APP_ENV: "development",
        GROQ_API_KEY: "",
        ALLOWED_ORIGINS: "http://localhost:3000,http://localhost:3001",
      },
    },
    {
      command: "npx next dev --port 3001",
      url: "http://localhost:3001",
      reuseExistingServer: !process.env.CI,
      timeout: 180_000,
      env: {
        NEXT_PUBLIC_API_URL: "http://localhost:8000",
      },
    },
  ],
});
