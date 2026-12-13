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
      feed_assets: {
        images: [{ url: "https://kubernetes.io/images/example.png", alt: "Release diagram" }],
        links: [{ url: "https://example.com/release-notes", label: "Release notes" }],
      },
      summary_eligible: true, enrichment: null,
    },
  }));
  await page.route("https://kubernetes.io/images/example.png", route => route.fulfill({ body: "<svg xmlns='http://www.w3.org/2000/svg' width='32' height='24'/>", contentType: "image/svg+xml" }));
  let generationRequests = 0;
  await page.route("**/api/me/articles/42/summary", route => {
    expect(route.request().method()).toBe("POST");
    generationRequests++;
    return route.fulfill({
      json: { provider: "gemini", summary: "A release improves deployment workflows.",
        explanation: "The new workflow simplifies release management.", topics: [], technologies: [] },
    });
  });
  await page.goto("/news");
  await page.getByRole("link", { name: "Example release" }).click();
  await expect(page).toHaveURL(/\/articles\/42$/);
  await expect(page.getByRole("heading", { name: "Example release" })).toBeVisible();
  await expect(page.getByText("The publisher announced a new release.")).toBeVisible();
  await page.getByRole("button", { name: "AI summarizer" }).click();
  await expect(page.getByRole("heading", { name: "AI summary" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Technical explanation" })).toBeVisible();
  await expect(page.getByRole("img", { name: "Release diagram" })).toBeVisible();
  await page.getByRole("button", { name: "Hide AI summary" }).click();
  await page.getByRole("button", { name: "AI summarizer" }).click();
  await expect(page.getByRole("heading", { name: "AI summary" })).toBeVisible();
  expect(generationRequests).toBe(1);
  const reference = page.locator("article > footer");
  await expect(reference.getByRole("heading", { name: "Source and references" })).toBeVisible();
  await expect(reference.getByRole("link", { name: "Read the original on Example Publisher" })).toHaveAttribute("href", article.original_url);
  await expect(reference.getByRole("link", { name: "Release notes" })).toHaveAttribute("href", "https://example.com/release-notes");
  await page.reload();
  await expect(reference.getByRole("link", { name: "Read the original on Example Publisher" })).toBeVisible();
  await page.getByRole("link", { name: "Back to news" }).click();
  await expect(page.getByRole("heading", { name: "Technology news" })).toBeVisible();
});
