import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("E1 positive (Case A): highlight, strength label, no-path, exercise hint and explanation", async ({
  page,
}) => {
  await page.goto("/questions/D01");
  await page.getByRole("button", { name: "Load a synthetic example" }).click();
  await page.getByRole("button", { name: "Check my answer" }).click();

  await expect(page.getByText("Not quite.")).toBeVisible();
  await expect(page.getByText("Provided", { exact: true })).toBeVisible();
  await expect(page.getByText("Seen in your answer and your explanation")).toBeVisible();
  await expect(page.locator("mark", { hasText: "8 is greater than 4" })).toBeVisible();
  await expect(page.getByText("No reviewed prerequisite path is available yet.")).toBeVisible();

  // Exercise E01: first wrong attempt -> hint; correct attempt -> explanation
  await expect(page.getByText("Practice: Pizza slices")).toBeVisible();
  await page.getByLabel("one of 8 equal slices").check();
  await page.getByRole("button", { name: "Check", exact: true }).click();
  await expect(page.getByText(/Hint:/)).toBeVisible();

  await page.getByLabel("one of 4 equal slices").check();
  await page.getByRole("button", { name: "Check", exact: true }).click();
  await expect(page.getByText(/Good thinking/)).toBeVisible();
  await expect(page.getByText(/1\/8 is smaller than 1\/4/)).toBeVisible();
});

test("E2 negation (Case B): correct answer, no finding, negated in How RootTrace decided", async ({
  page,
}) => {
  await page.goto("/questions/D01");
  await page.getByLabel("1/4", { exact: true }).check();
  await page.getByRole("button", { name: "Type explanation" }).click();
  await page
    .getByLabel(/Explain your thinking/i)
    .fill("A bigger bottom number does not make a fraction bigger.");
  await page.getByRole("button", { name: "Check my answer" }).click();

  await expect(page.getByText("Your answer is correct.")).toBeVisible();
  await expect(page.getByText("We found a possible misconception")).toHaveCount(0);
  await expect(page.getByText("How RootTrace decided")).toBeVisible();
  await expect(page.getByText(/negated this idea/i)).toBeVisible();
});

test("E3 choice-only (Case C): pattern check, more reasoning notice, no finding, no exercise", async ({
  page,
}) => {
  await page.goto("/questions/D01");
  await page.getByLabel("1/8", { exact: true }).check();
  await page.getByRole("button", { name: "Check my answer" }).click();

  await expect(page.getByText("Not provided", { exact: true })).toBeVisible();
  await expect(page.getByText("Pattern check")).toBeVisible();
  await expect(page.getByText(/Add a short sentence explaining your answer/)).toBeVisible();
  await expect(page.getByText("We found a possible misconception")).toHaveCount(0);
  await expect(page.getByText(/Practice:/)).toHaveCount(0);
});

test("E4 safety stop: safety message shown and no result fields appear", async ({ page }) => {
  await page.route("**/api/v1/diagnoses", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        content_version: "2026.12-draft",
        correctness: null,
        explanation: {
          status: "safety_stop",
          text: null,
          redactions: [],
          highlights: [],
        },
        findings: [],
        pattern_checks: [],
        not_confirmed: [],
        notices: [],
        safety_message:
          "If you are going through a hard time or feel unsafe, please stop using this app and talk to a trusted adult right now.",
        mode: "rules_only",
      }),
    });
  });

  await page.goto("/questions/D01");
  await page.getByLabel("1/8", { exact: true }).check();
  await page.getByRole("button", { name: "Type explanation" }).click();
  await page.getByLabel(/Explain your thinking/i).fill("fixture_unsafe_term");
  await page.getByRole("button", { name: "Check my answer" }).click();

  await expect(page.getByText("Please talk to a trusted adult")).toBeVisible();
  await expect(page.getByText(/trusted adult right now/)).toBeVisible();
  await expect(page.getByText("Correct option:")).toHaveCount(0);
  await expect(page.getByText("We found a possible misconception")).toHaveCount(0);
});

test("E5 approved path: path steps appear in order", async ({ page }) => {
  await page.route("**/api/v1/diagnoses", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        content_version: "2026.12-draft",
        correctness: { is_correct: false, correct_option_id: "B" },
        explanation: {
          status: "analysed",
          text: "1/8 is greater because 8 is greater than 4.",
          redactions: [],
          highlights: [{ start: 23, end: 42, misconception_id: "M01", source: "rule" }],
        },
        findings: [
          {
            misconception_id: "M01",
            name: "Bigger bottom number, bigger fraction",
            student_message:
              "Your explanation suggests that a bigger bottom number makes a fraction bigger.",
            strength: "choice_and_explanation",
            strength_label: "Seen in your answer and your explanation",
            quote: "8 is greater than 4",
            span: { start: 23, end: 42 },
            idea_to_practise: {
              concept_id: "F2",
              name: "What the top and bottom numbers count",
            },
            trace: {
              status: "reviewed_path",
              message: "Reviewed prerequisite path found.",
              steps: [
                { concept_id: "F2", name: "What the top and bottom numbers count" },
                { concept_id: "F3", name: "Fractions on a number line" },
                { concept_id: "F5", name: "Comparing fractions" },
              ],
            },
            exercise_id: "E01",
          },
        ],
        pattern_checks: [],
        not_confirmed: [],
        notices: [],
        safety_message: null,
        mode: "rules_only",
      }),
    });
  });

  await page.goto("/questions/D01");
  await page.getByRole("button", { name: "Load a synthetic example" }).click();
  await page.getByRole("button", { name: "Check my answer" }).click();

  await expect(page.getByText("F2: What the top and bottom numbers count")).toBeVisible();
  await expect(page.getByText("F3: Fractions on a number line")).toBeVisible();
  await expect(page.getByText("F5: Comparing fractions")).toBeVisible();
});

test("E6 keyboard-only: Case A completed without a mouse", async ({ page }) => {
  await page.goto("/questions/D01");
  const radioA = page.getByLabel("1/8", { exact: true });
  await radioA.focus();
  await page.keyboard.press("Space");
  await expect(radioA).toBeChecked();

  const typeBtn = page.getByRole("button", { name: "Type explanation" });
  await typeBtn.focus();
  await page.keyboard.press("Enter");
  await page.keyboard.press("Tab");
  await page.keyboard.type("1/8 is greater because 8 is greater than 4.");
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");

  await expect(page.getByText("Seen in your answer and your explanation")).toBeVisible();
});

test("E7 accessibility: axe-core scan reports zero serious or critical violations", async ({
  page,
}) => {
  await page.goto("/questions/D01");
  const initialScan = await new AxeBuilder({ page }).analyze();
  const initialSerious = initialScan.violations.filter(
    (v) => v.impact === "serious" || v.impact === "critical"
  );
  expect(initialSerious).toEqual([]);

  await page.getByRole("button", { name: "Load a synthetic example" }).click();
  await page.getByRole("button", { name: "Check my answer" }).click();
  await expect(page.getByText("Seen in your answer and your explanation")).toBeVisible();

  const resultScan = await new AxeBuilder({ page }).analyze();
  const resultSerious = resultScan.violations.filter(
    (v) => v.impact === "serious" || v.impact === "critical"
  );
  expect(resultSerious).toEqual([]);
});

test("E8 all six questions D01-D06 and mobile viewport overflow check", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/questions");
  for (const qid of ["D01", "D02", "D03", "D04", "D05", "D06"]) {
    await expect(page.getByText(`Question ${qid}`)).toBeVisible();
  }
  const hasOverflow = await page.evaluate(
    () => document.documentElement.scrollWidth > window.innerWidth
  );
  expect(hasOverflow).toBe(false);

  const cases = [
    { id: "D01", opt: "1/8", expl: "8 is greater than 4", quote: "8 is greater than 4" },
    { id: "D02", opt: "3/8", expl: "3/8 has a bigger top number", quote: "bigger top number" },
    { id: "D03", opt: "three and five", expl: "It means two separate numbers", quote: "two separate numbers" },
    { id: "D04", opt: "2/5", expl: "I just add the tops and bottoms", quote: "add the tops" },
    { id: "D05", opt: "Bar B", expl: "The parts can have different sizes", quote: "different sizes" },
    { id: "D06", opt: "3/4", expl: "Add 1 to both top and bottom", quote: "Add 1 to both" },
  ];

  await page.setViewportSize({ width: 1440, height: 900 });
  for (const c of cases) {
    await page.goto(`/questions/${c.id}`);
    await page.getByLabel(c.opt, { exact: true }).check();
    await page.getByRole("button", { name: "Type explanation" }).click();
    await page.getByLabel(/Explain your thinking/i).fill(c.expl);
    await page.getByRole("button", { name: "Check my answer" }).click();
    await expect(page.locator("mark", { hasText: c.quote })).toBeVisible();
  }
});

test("E9 dual-mode explanation: all D01-D06 reasoning options, choice-only stays at Step 2", async ({
  page,
}) => {
  const checks = [
    { id: "D01", unsure: /I'm not sure how to compare these fractions/ },
    { id: "D02", unsure: /I'm not sure how to compare fractions with different bottom numbers/ },
    { id: "D03", unsure: /I'm not sure how to read this fraction in words/ },
    { id: "D04", unsure: /I'm not sure how to add fractions with different bottom numbers/ },
    { id: "D05", unsure: /I'm not sure which picture shows/ },
    { id: "D06", unsure: /I'm not sure how to check if two fractions are equal/ },
  ];
  for (const item of checks) {
    await page.goto(`/questions/${item.id}`);
    await expect(page.getByText(item.unsure)).toBeVisible();
  }

  // On D01: selecting misconception reasoning choice alone produces pattern check (Step 2), never Step 3 or finding
  await page.goto("/questions/D01");
  await page.getByLabel("1/8", { exact: true }).check();
  await page.getByLabel(/bigger bottom number, and 8 is greater than 4/).check();
  await page.getByRole("button", { name: "Check my answer" }).click();
  await expect(page.getByText("Reasoning option selected", { exact: true })).toBeVisible();
  await expect(page.getByText(/Your selected option records how you described your thinking/)).toBeVisible();
  await expect(page.getByText("Your answer suggests a possible pattern")).toBeVisible();
  await expect(page.getByText("Not confirmed yet")).toBeVisible();
  await expect(page.getByText("We found a possible misconception")).toHaveCount(0);
  await expect(
    page.locator('nav[aria-label="Diagnosis progress"] li[aria-current="step"] span').first()
  ).toHaveText("2");

  // Correct answer (1/4) + misconception reasoning choice produces tentative pattern check (Step 2), never finding or Step 3
  await page.getByLabel("1/4", { exact: true }).check();
  await page.getByLabel(/bigger bottom number, and 8 is greater than 4/).check();
  await page.getByRole("button", { name: "Check my answer" }).click();
  await expect(page.getByText("Your answer is correct.")).toBeVisible();
  await expect(page.getByText("Your answer suggests a possible pattern")).toBeVisible();
  await expect(page.getByText("We found a possible misconception")).toHaveCount(0);
  await expect(
    page.locator('nav[aria-label="Diagnosis progress"] li[aria-current="step"] span').first()
  ).toHaveText("2");

  // Correct reasoning + correct option produces "We need a little more reasoning" and zero findings
  await page.getByLabel("1/4", { exact: true }).check();
  await page.getByLabel(/has fewer equal parts/).check();
  await page.getByRole("button", { name: "Check my answer" }).click();
  await expect(page.getByText("Your answer is correct.")).toBeVisible();
  await expect(page.getByText("We need a little more reasoning")).toBeVisible();
  await expect(page.getByText("Pattern check")).toHaveCount(0);
  await expect(page.getByText("We found a possible misconception")).toHaveCount(0);

  // Clicking "Write in your own words" switches to Type mode, preserves answer, clears stale results, does not prefill text
  await page.getByRole("button", { name: "Write in your own words" }).click();
  await expect(page.getByLabel(/Explain your thinking/i)).toHaveValue("");
  await expect(page.getByLabel("1/4", { exact: true })).toBeChecked();
  await expect(page.getByText("We need a little more reasoning")).toHaveCount(0);
});

test("E10 synthetic examples load independently for all D01-D06 and verify findings", async ({
  page,
}) => {
  const expectedDemos = [
    { id: "D01", quote: "8 is greater than 4", exTitle: "Practice: Pizza slices" },
    { id: "D02", quote: "bigger top number", exTitle: "Practice: Same amount as 1/2" },
    { id: "D03", quote: "two separate numbers", exTitle: "Practice: What 3/5 means" },
    { id: "D04", quote: "add the tops", exTitle: "Practice: Add with the same bottom number" },
    { id: "D05", quote: "different sizes", exTitle: "Practice: Equal parts of a bar" },
    {
      id: "D06",
      quote: "Adding 1 to both",
      exTitle: "Practice: What the bottom number tells us",
    },
  ];

  for (const item of expectedDemos) {
    await page.goto(`/questions/${item.id}`);
    await page.getByRole("button", { name: "Load a synthetic example" }).click();
    // Should switch to Type explanation mode without auto-submitting
    await expect(page.getByLabel(/Explain your thinking/i)).toBeVisible();
    await expect(page.getByText("We found a possible misconception")).toHaveCount(0);

    await page.getByRole("button", { name: "Check my answer" }).click();
    await expect(page.getByText("We found a possible misconception")).toBeVisible();
    await expect(page.locator("mark", { hasText: item.quote })).toBeVisible();
    await expect(page.getByText(item.exTitle)).toBeVisible();
  }
});
