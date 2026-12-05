import { expect, test } from "@playwright/test";

test("opens an article page with publisher text and a reference at the end", async ({ page }) => {
  const article = {
    id: 42, title: "Example release", original_url: "https://example.com/news/release",
    published_at: "2026-12-01T10:00:00Z", source: { slug: "example", name: "Example Publisher" },
    tags: [{ id: 1, kind: "topic", slug: "emerging-tech", name: "Emerging tech" }],
  };
  await page.route("**/api/articles?**", (route) => route.fulfill({
    json: { items: [article], page: 1, has_next: false },
  }));
  await page.route("**/api/articles/42", (route) => route.fulfill({
    json: {
      ...article, feed_text: "The publisher announced a new release.", license_url: null,
      enrichment: { provider: "gemini", summary: "A release improves deployment workflows.", explanation: "The new workflow simplifies release management.", topics: [], technologies: [] },
    },
  }));
  await page.goto("/");
  await page.getByRole("link", { name: "Example release" }).click();
  await expect(page).toHaveURL(/\/articles\/42$/);
  await expect(page.getByRole("heading", { name: "Example release" })).toBeVisible();
  await expect(page.getByText("The publisher announced a new release.")).toBeVisible();
  await expect(page.getByRole("heading", { name: "AI summary" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Technical explanation" })).toBeVisible();
  const reference = page.locator("article > footer");
  await expect(reference.getByRole("heading", { name: "Reference" })).toBeVisible();
  await expect(reference.getByRole("link")).toHaveAttribute("href", article.original_url);
  await page.reload();
  await expect(reference.getByRole("link")).toBeVisible();
  await page.getByRole("link", { name: "Back to news" }).click();
  await expect(page.getByRole("heading", { name: "Technology news" })).toBeVisible();
});
