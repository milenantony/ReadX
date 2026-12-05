import { defineConfig } from "@playwright/test";

const baseURL = process.env.READX_TEST_BASE_URL || "http://127.0.0.1:5173";

export default defineConfig({
  testDir: "tests",
  use: {
    baseURL,
    ignoreHTTPSErrors: process.env.READX_TEST_ALLOW_SELF_SIGNED === "1",
    channel: process.env.PLAYWRIGHT_CHANNEL,
  },
  webServer: process.env.READX_TEST_BASE_URL ? undefined : {
    command: "npm run dev",
    url: "http://127.0.0.1:5173",
    reuseExistingServer: true,
  },
});
