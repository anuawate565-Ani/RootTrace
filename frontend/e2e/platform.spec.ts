import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("P1 student end-to-end workflow: login -> dashboard -> solve -> diagnosis -> journal", async ({
  page,
}) => {
  await page.goto("/auth");
  await page.getByRole("button", { name: /Student Demo/i }).click();
  await page.getByRole("button", { name: "Sign in", exact: true }).last().click();

  await expect(page.getByRole("heading", { name: /Welcome back, Ananya Demo/i })).toBeVisible();
  await page.getByRole("tab", { name: /My Learning/i }).click();
  await page.getByRole("button", { name: "Class 5" }).click();
  await expect(page.getByText("Which decimal is greater, 0.4 or 0.38?")).toBeVisible();

  await page.goto("/solve/DEC-5-02");
  await page.getByLabel("0.38").check();
  const textBtn = page.getByRole("button", { name: "Type / Speak" });
  if ((await textBtn.count()) > 0) await textBtn.click();
  await page.getByPlaceholder(/Why did you choose this answer/i).fill(
    "0.38 is bigger because 38 is greater than 4."
  );
  await page.getByRole("button", { name: "Check my answer" }).click();

  await expect(page.getByText("Longer decimal is always bigger")).toBeVisible();
  await expect(page.getByLabel("Your submitted explanation")).toContainText(
    "0.38 is bigger because 38 is greater than 4."
  );
  await expect(page.getByLabel("Suggested solution and expected reasoning")).toBeVisible();
  await expect(page.locator("mark", { hasText: "38 is greater than 4" }).first()).toBeVisible();
  await expect(page.getByText(/Practice: Compare tenths first/i)).toBeVisible();

  await page.reload();
  await expect(page.getByLabel("Latest saved attempt")).toContainText(
    "0.38 is bigger because 38 is greater than 4."
  );

  await page.goto("/student");
  await page.getByRole("tab", { name: /Mistake Journal/i }).click();
  await expect(page.getByText("DEC-5-02").first()).toBeVisible();
});

test("P2 teacher end-to-end workflow: login -> insights -> studio -> reports", async ({ page }) => {
  await page.goto("/auth");
  await page.getByRole("button", { name: /Teacher Demo/i }).click();
  await page.getByRole("button", { name: "Sign in", exact: true }).last().click();

  await expect(page.getByRole("heading", { name: "Teacher Hub" })).toBeVisible();
  await page.getByRole("tab", { name: "Class Insights" }).click();
  await expect(page.getByRole("heading", { name: "Evidence-Supported Patterns" })).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Tentative Patterns (Unconfirmed)" })
  ).toBeVisible();

  await page.getByRole("tab", { name: "Question Studio" }).click();
  await page.getByRole("button", { name: "Generate Draft" }).click();
  await expect(page.getByText(/Generated via deterministic local template/i)).toBeVisible();

  await page.getByRole("tab", { name: /Teacher Review/i }).click();
  await expect(page.getByText(/Attempt #/i).first()).toBeVisible();
  await expect(page.getByText(/Latest attempt per student & question only/i)).toBeVisible();

  await page.getByRole("tab", { name: "Reports" }).click();
  await expect(page.getByRole("link", { name: "Download CSV" })).toBeVisible();
});

test("P3 interactive visual lab and concept map workflows", async ({ page }) => {
  await page.goto("/visuals");
  await expect(page.getByRole("heading", { name: "Interactive Visual Math Lab" })).toBeVisible();
  await page.getByRole("tab", { name: "Decimals (3D)" }).click();
  await expect(page.getByText(/Decimal A: 0.40/)).toBeVisible();
  await page.getByRole("tab", { name: "Algebra" }).click();
  await page.getByRole("button", { name: /Subtract 3 from both sides/i }).click();
  await expect(page.getByText(/2x = 8/)).toBeVisible();
  await page.getByRole("tab", { name: "Geometry (3D)" }).click();
  await expect(page.getByText("60 cm³")).toBeVisible();

  await page.goto("/concepts");
  await expect(
    page.getByRole("heading", { name: "Concept Map & Learning Paths" })
  ).toBeVisible();
  await expect(page.getByText(/Dashed = Draft/i)).toBeVisible();
});

test("P4 accessibility: axe-core scan on new routes", async ({ page }) => {
  for (const path of ["/visuals", "/concepts", "/auth", "/settings"]) {
    await page.goto(path);
    await page.waitForTimeout(300);
    const results = await new AxeBuilder({ page }).analyze();
    const severe = results.violations.filter(
      (v) => v.impact === "serious" || v.impact === "critical"
    );
    expect(severe, `Axe violations on ${path}: ${JSON.stringify(severe)}`).toEqual([]);
  }
});

test("P5 admin end-to-end workflow: login -> Admin Console -> issue invite", async ({ page }) => {
  await page.goto("/auth");
  await page.getByRole("button", { name: /Admin Demo/i }).click();
  await page.getByRole("button", { name: "Sign in", exact: true }).last().click();

  await expect(page.getByRole("heading", { name: "Teacher Hub" })).toBeVisible();
  await page.getByRole("tab", { name: "Admin Console" }).click();
  await expect(page.getByRole("heading", { name: "Issue Teacher Invite" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Catalogue Review Status" })).toBeVisible();
  await page.getByRole("button", { name: "Generate Single-Use Invite" }).click();
  await expect(page.getByText(/RT-TCH-/)).toBeVisible();
});

test("P6 INT-6-01 explanation display separation and integer reasoning cases", async ({ page }) => {
  await page.goto("/auth");
  await page.getByRole("button", { name: /Student Demo/i }).click();
  await page.getByRole("button", { name: "Sign in", exact: true }).last().click();
  await expect(page.getByRole("heading", { name: /Welcome back, Ananya Demo/i })).toBeVisible();

  await page.goto("/solve/INT-6-01");
  await page.getByLabel("2", { exact: true }).check();
  await page
    .getByLabel("Your explanation")
    .fill("I got 2 because I added 3 and 5, then subtracted 6.");
  await page.getByRole("button", { name: "Check my answer" }).click();
  await expect(page.getByLabel("Your submitted explanation")).toContainText(
    "I got 2 because I added 3 and 5, then subtracted 6."
  );
  await expect(page.getByLabel("Suggested solution and expected reasoning")).toContainText(
    "-3 + 5 = 2 on the integer number line."
  );
  await expect(page.getByText(/Answer correctness does not confirm your reasoning/i)).toBeVisible();

  await page
    .getByLabel("Your explanation")
    .fill("I ignored the negative sign and treated -3 as positive 3. Then I added 3 and 5.");
  await page.getByRole("button", { name: "Check my answer" }).click();
  await expect(page.getByText("Larger magnitude negative is greater")).toBeVisible();
  await expect(page.getByLabel("Your submitted explanation")).toContainText(
    "ignored the negative sign"
  );
});
