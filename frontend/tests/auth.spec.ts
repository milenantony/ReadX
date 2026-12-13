import { randomUUID } from "node:crypto";
import { expect, test } from "@playwright/test";

test("register, sign in, revisit the protected account, and sign out", async ({ page }) => {
  const email = `${randomUUID()}@example.com`;
  const password = "ReadX-test-password";
  await page.goto("/account");
  await page.getByRole("button", { name: "Create an account" }).click();
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Register" }).click();
  await expect(page.getByRole("status")).toHaveText("Account created. Sign in to continue.");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page).toHaveURL("/");
  const session = (await page.context().cookies()).find((cookie) => cookie.name === "readx_session");
  expect(session).toMatchObject({ httpOnly: true, sameSite: "Strict", secure: page.url().startsWith("https:") });
  await page.goto("/account");
  await expect(page.getByRole("heading", { name: "Your account" })).toBeVisible();
  await page.getByRole("banner").getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByRole("banner").getByRole("link", { name: "Sign in" })).toBeVisible();
  const response = await page.request.get("/api/auth/me");
  expect(response.status()).toBe(401);
});
