import { randomUUID } from "node:crypto";
import { expect, test } from "@playwright/test";

test("discover news and keep personalized preferences across reload", async ({ page }) => {
  test.skip(!process.env.READX_TEST_LIVE_NEWS, "Requires seeded and tagged news in a test database.");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/news");
  const news = page.getByRole("region", { name: "Technology news" });
  const articles = news.getByRole("article");
  await news.getByLabel("Topic").selectOption("incidents");
  await news.getByLabel("Technology").selectOption("openai");
  await expect(articles.first()).toContainText("OpenAI Status");
  await expect(page.locator("body")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await news.getByLabel("Topic").focus();
  await page.keyboard.press("Tab");
  await expect(news.getByLabel("Technology")).toBeFocused();

  const email = `${randomUUID()}@example.com`;
  const password = "ReadX-personalization-test";
  await page.getByRole("link", { name: "Sign in", exact: true }).click();
  await page.getByRole("button", { name: "Create an account" }).click();
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Register" }).click();
  await expect(page.getByRole("status")).toHaveText("Account created. Sign in to continue.");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page.getByRole("banner").getByRole("button", { name: "Sign out" })).toBeVisible();
  await page.getByRole("link", { name: "News", exact: true }).click();

  await page.setViewportSize({ width: 1280, height: 800 });
  await news.getByRole("button", { name: "For you" }).click();
  await expect(news.getByText(/No matching articles/)).toBeVisible();
  await news.getByText("Follow topics and technologies", { exact: true }).click();
  await news.getByRole("checkbox", { name: "OpenAI", exact: true }).check();
  await news.getByRole("button", { name: "Save preferences" }).click();
  await expect(news.getByRole("status")).toHaveText("Preferences saved.");
  await expect(articles.first()).toContainText("OpenAI");
  await page.reload();
  await news.getByRole("button", { name: "For you" }).click();
  await news.getByText("Follow topics and technologies", { exact: true }).click();
  await expect(news.getByRole("checkbox", { name: "OpenAI", exact: true })).toBeChecked();
  await expect(articles.first()).toContainText("OpenAI");
});

test("news feed retries a failed load and shows an empty result", async ({ page }) => {
  let shouldFail = true;
  await page.route("**/api/articles?**", async (route) => {
    if (shouldFail) {
      await route.fulfill({ status: 503, json: {} });
    } else {
      await route.fulfill({ json: { items: [], page: 1, has_next: false } });
    }
  });
  await page.goto("/news");
  const news = page.getByRole("region", { name: "Technology news" });
  await expect(news.getByRole("alert")).toHaveText("Could not load the news feed.");
  shouldFail = false;
  await news.getByRole("button", { name: "Try again" }).click();
  await expect(news.getByText("No articles found.")).toBeVisible();
});
