import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  reporter: "list",
  timeout: 30_000,
  use: {
    baseURL: "http://127.0.0.1:8010",
    headless: true,
  },
  webServer: process.env.PLAYWRIGHT_SKIP_WEBSERVER
    ? undefined
    : {
        command:
          ".venv\\Scripts\\python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8010",
        cwd: "..",
        port: 8010,
        reuseExistingServer: false,
        env: {
          LLM_ENABLED: "false",
          APP_ENV: "demo",
        },
      },
});
