import { expect, test } from "@playwright/test";

test("opens coverage rankings and renders the selected daily history", async ({ page }) => {
  const item = {
    slug: "kubernetes", name: "Kubernetes", articles: 3, publisher_days: 2, attention_score: 8,
    previous_articles: 1, growth_percent: 200, direction: "rising",
  };
  await page.route("**/api/trends?**", (route) => route.fulfill({
    json: { start: "2026-11-28", end: "2026-12-04", previous_start: "2026-11-21", previous_end: "2026-11-27", items: [item] },
  }));
  await page.route("**/api/trends/kubernetes?**", (route) => route.fulfill({
    json: { slug: item.slug, name: item.name, days: [{ day: "2026-12-04", articles: 3, publishers: 2 }] },
  }));
  await page.goto("/news");
  await page.getByRole("navigation", { name: "Main navigation" }).getByRole("link", { name: "Tech trends" }).click();
  await expect(page.getByRole("heading", { name: "Tech trends" })).toBeVisible();
  await expect(page.getByRole("table", { name: "Coverage rankings" })).toContainText("rising (+200%)");
  await page.getByRole("button", { name: "Kubernetes", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Kubernetes daily coverage" })).toBeVisible();
  await expect(page.getByRole("list", { name: "Daily article counts" })).toContainText("Dec 4");
  await page.getByLabel("Period").selectOption("14");
  await expect(page.getByRole("table", { name: "Coverage rankings" })).toBeVisible();
});

test("renders live publisher highlights and weekly coverage", async ({ page }) => {
  test.skip(!process.env.READX_TEST_LIVE_NEWS, "Requires populated feed data and trend snapshots.");
  await page.goto("/trends");
  const rankings = page.getByRole("table", { name: "Coverage rankings" });
  await expect(rankings).toBeVisible();
  await expect(page.getByRole("list", { name: "Daily article counts" }).getByRole("listitem")).toHaveCount(30);
  await page.getByRole("combobox", { name: "Coverage" }).selectOption("topic");
  await expect(rankings).toBeVisible();
  const articles = await page.request.get("/api/articles?source=kubernetes&page_size=1");
  const { items } = await articles.json();
  await page.goto(`/articles/${items[0].id}`);
  await expect(page.getByRole("heading", { name: /^(Publisher highlights|AI summary)$/ })).toBeVisible();
  await expect(page.locator("article > footer").getByRole("link")).toHaveAttribute("href", items[0].original_url);
});
