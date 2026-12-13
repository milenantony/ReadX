import { expect, test } from "@playwright/test";

test("browse imported news, change the page, and filter by publisher", async ({ page }) => {
  test.skip(!process.env.READX_TEST_LIVE_NEWS, "Requires a database populated by the RSS import.");
  await page.goto("/news");
  const news = page.getByRole("region", { name: "Technology news" });
  const articles = news.getByRole("article");
  await expect(articles.first()).toBeVisible();
  const firstLink = await articles.first().getByRole("link").getAttribute("href");
  expect(firstLink).toMatch(/^\/articles\/\d+$/);
  await news.getByRole("button", { name: "Next" }).click();
  await expect(news.getByText("Page 2", { exact: true })).toBeVisible();
  await expect(articles.first().getByRole("link")).not.toHaveAttribute("href", firstLink!);
  await news.getByLabel("Publisher").selectOption("github");
  await expect(articles.first()).toContainText("GitHub Blog");
  await expect(articles.filter({ hasNotText: "GitHub Blog" })).toHaveCount(0);
  await news.getByLabel("Sort").selectOption("oldest");
  await expect(articles.first()).toContainText("GitHub Blog");
});
