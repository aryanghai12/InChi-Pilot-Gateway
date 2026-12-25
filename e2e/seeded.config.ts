import { defineConfig } from "@playwright/test";
import base from "./playwright.config";

if (process.env.E2E_BACKEND !== "1" || process.env.E2E_API_ONLY === "1") {
  throw new Error("Use a running isolated stack loaded with seed_demo and E2E_BACKEND=1");
}

export default defineConfig({
  ...base,
  testDir: "./seeded",
  workers: 1,
  retries: 0,
  use: { ...base.use, trace: "off" },
});
