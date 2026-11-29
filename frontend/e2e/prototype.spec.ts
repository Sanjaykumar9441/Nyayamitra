import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

async function setTheme(page: import("@playwright/test").Page, theme: "light" | "dark") {
  const toggle = page.getByRole("button", { name: /^Theme:/ });
  for (let attempt = 0; attempt < 3; attempt += 1) {
    const current = (await toggle.getAttribute("aria-label"))?.replace("Theme: ", "");
    if (current === theme) {
      await expect(page.locator("html")).toHaveClass(theme === "dark" ? /dark/ : /(?!.*dark)/);
      return;
    }
    await toggle.click();
    await expect(toggle).toHaveAttribute("aria-label", /^Theme:/);
  }
  await expect(toggle).toHaveAttribute("aria-label", `Theme: ${theme}`);
  await expect(page.locator("html")).toHaveClass(theme === "dark" ? /dark/ : /(?!.*dark)/);
}

test.beforeEach(async ({ page }) => {
  await page.goto("/auth");
  await page.getByLabel("Email address").fill("e2e@example.test");
  await page.getByLabel("Password").fill("Test-password-42!");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
});

test("home is responsive, bilingual, and has no critical accessibility violations", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Understand your rights in your own language" })).toBeVisible();
  const mobileViolations = await new AxeBuilder({ page }).analyze();
  expect(mobileViolations.violations.filter((violation) => violation.impact === "critical")).toEqual([]);

  await page.getByLabel("Language", { exact: true }).selectOption("te");
  await expect(page.getByRole("heading", { name: "మీ భాషలో మీ హక్కులను అర్థం చేసుకోండి" })).toBeVisible();
  await page.setViewportSize({ width: 1440, height: 900 });
  await expect(page.getByRole("navigation", { name: "ప్రధాన నావిగేషన్" })).toBeVisible();
});

test("assistant fits the mobile viewport in Telugu", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await page.goto("/");
  await page.locator(".language-control select").selectOption("te");
  await setTheme(page, "light");
  await page.goto("/assistant");
  await page.evaluate(async () => {
    await document.fonts.ready;
  });
  const metrics = await page.evaluate(() => ({
    viewport: window.innerWidth,
    clientWidth: document.documentElement.clientWidth,
    scrollWidth: document.documentElement.scrollWidth,
    bodyScrollWidth: document.body.scrollWidth,
    elements: Array.from(document.body.querySelectorAll("*"))
      .map((element) => {
        const rect = element.getBoundingClientRect();
        return { tag: element.tagName, className: element.className, left: rect.left, right: rect.right, width: rect.width, clientWidth: element.clientWidth, scrollWidth: element.scrollWidth };
      })
      .filter((element) => element.left < -1 || element.right > window.innerWidth + 1 || element.scrollWidth > element.clientWidth + 1)
      .slice(0, 12),
  }));
  expect(metrics.scrollWidth <= metrics.clientWidth, JSON.stringify(metrics)).toBe(true);
});

test("signing out clears the session and restores Supabase account forms", async ({ page }) => {
  await page.goto("/auth");
  await expect(page.getByRole("heading", { name: "You are signed in" })).toBeVisible();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByLabel("Email address")).toBeVisible();
  await expect(page.getByLabel("Password")).toBeVisible();
});

test("MVP routes render in both languages on mobile and desktop", async ({ page }) => {
  test.setTimeout(600_000);
  const routes = [
    "/", "/auth", "/dashboard", "/assistant", "/intake", "/matters",
    "/matters/demo", "/drafts", "/drafts/demo", "/documents", "/legal-aid",
    "/settings", "/about", "/sources", "/disclaimer",
  ];

  for (const locale of ["en", "te"] as const) {
    await page.goto("/");
    await page.locator(".language-control select").selectOption(locale);
    for (const theme of ["light", "dark"] as const) {
      await setTheme(page, theme);
      for (const width of [360, 1440]) {
        await page.setViewportSize({ width, height: 900 });
        for (const route of routes) {
          await page.goto(route);
          await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
          await page.evaluate(async () => {
            await document.fonts.ready;
          });
          const layoutFits = await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth);
          const overflowDetails = layoutFits ? "" : await page.evaluate(() =>
            JSON.stringify({
              viewport: window.innerWidth,
              document: { clientWidth: document.documentElement.clientWidth, scrollWidth: document.documentElement.scrollWidth },
              body: { clientWidth: document.body.clientWidth, scrollWidth: document.body.scrollWidth },
              elements: Array.from(document.body.querySelectorAll("*"))
                .map((element) => {
                  const rect = element.getBoundingClientRect();
                  return { tag: element.tagName, className: element.className, left: rect.left, right: rect.right, width: rect.width, clientWidth: element.clientWidth, scrollWidth: element.scrollWidth };
                })
                .filter((element) => element.left < -1 || element.right > window.innerWidth + 1 || element.scrollWidth > element.clientWidth + 1)
                .slice(0, 12),
            }),
          );
          expect(layoutFits, `${route} overflows at ${width}px in ${locale}/${theme}: ${overflowDetails}`).toBe(true);
          const result = await new AxeBuilder({ page }).analyze();
          expect(result.violations.filter((violation) => violation.impact === "critical"), `${route} at ${width}px in ${locale}/${theme}`).toEqual([]);
          expect(result.violations.filter((violation) => violation.id === "color-contrast"), `${route} has text contrast failures in ${locale}/${theme}`).toEqual([]);
        }
      }
    }
  }
});

test("assistant shows an explicit unverified response and urgent help is reachable", async ({ page }) => {
  await page.goto("/assistant");
  await page.getByLabel("Describe your question in your own words").fill("Example demo question");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText(/I couldn't verify an answer from the reviewed official sources/)).toBeVisible();

  await page.getByRole("button", { name: "Need urgent help?" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await expect(page.getByText(/No emergency phone number has been verified/)).toBeVisible();
});

test("theme toggle cycles through all modes and persists", async ({ page }) => {
  await page.goto("/");
  const toggle = page.getByRole("button", { name: /^Theme:/ });
  await expect(toggle).toHaveAttribute("aria-label", "Theme: system");
  await toggle.click();
  await expect(toggle).toHaveAttribute("aria-label", "Theme: light");
  await page.reload();
  await expect(page.getByRole("button", { name: /^Theme:/ })).toHaveAttribute("aria-label", "Theme: light");
  await page.getByRole("button", { name: "Theme: light" }).click();
  await expect(page.getByRole("button", { name: /^Theme:/ })).toHaveAttribute("aria-label", "Theme: dark");
  await page.reload();
  await expect(page.getByRole("button", { name: /^Theme:/ })).toHaveAttribute("aria-label", "Theme: dark");
  await page.getByRole("button", { name: "Theme: dark" }).click();
  await expect(page.getByRole("button", { name: /^Theme:/ })).toHaveAttribute("aria-label", "Theme: system");
});

test("system theme applies before first paint and reduced motion keeps the static hero", async ({ page }) => {
  await page.emulateMedia({ colorScheme: "dark" });
  await page.goto("/");
  await expect(page.locator("html")).toHaveClass(/dark/);
  await expect(page.getByRole("button", { name: /^Theme:/ })).toHaveAttribute("aria-label", "Theme: system");

  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.reload();
  await expect(page.getByTestId("hero-static-fallback")).toBeVisible();
  await expect(page.locator(".hero-canvas canvas")).toHaveCount(0);
});

test("theme and high-contrast controls remain available on mobile", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await page.goto("/");
  const themeToggle = page.getByRole("button", { name: /^Theme:/ });
  await expect(themeToggle).toBeVisible();
  await themeToggle.click();
  await expect(themeToggle).toHaveAttribute("aria-label", "Theme: light");

  await page.getByRole("button", { name: "Open navigation" }).click();
  const contrastToggle = page.getByRole("button", { name: "High contrast" });
  await contrastToggle.click();
  await expect(contrastToggle).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByTestId("hero-static-fallback")).toBeVisible();
});

test("high-contrast mode remains active across both color themes", async ({ page }) => {
  await page.goto("/");
  await setTheme(page, "light");
  await page.goto("/settings");
  const contrastToggle = page.getByRole("banner").getByRole("button", { name: "High contrast" });
  await contrastToggle.click();
  await expect(page.locator("html")).toHaveClass(/high-contrast/);
  let result = await new AxeBuilder({ page }).analyze();
  expect(result.violations.filter((violation) => violation.impact === "critical")).toEqual([]);
  expect(result.violations.filter((violation) => violation.id === "color-contrast")).toEqual([]);

  await page.getByRole("button", { name: "Theme: light" }).click();
  await expect(page.locator("html")).toHaveClass(/dark/);
  await expect(page.locator("html")).toHaveClass(/high-contrast/);
  result = await new AxeBuilder({ page }).analyze();
  expect(result.violations.filter((violation) => violation.impact === "critical")).toEqual([]);
  expect(result.violations.filter((violation) => violation.id === "color-contrast")).toEqual([]);

  await contrastToggle.click();
  await expect(page.locator("html")).not.toHaveClass(/high-contrast/);
});

test("intake saves a matter and connects it to chat, drafts, checklist, and directory", async ({ page }) => {
  const matterTitle = `Fictional demo scenario ${Date.now()}`;
  await page.goto("/intake");
  await page.getByLabel(/What happened/).fill(matterTitle);
  await page.getByLabel(/this demo saves the information/i).check();
  await page.getByRole("button", { name: "Create matter" }).click();
  await page.getByRole("link", { name: "Open workspace" }).click();
  await expect(page.getByRole("heading", { name: matterTitle })).toBeVisible();
  const [matterExport] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "Export workspace JSON" }).click(),
  ]);
  expect(matterExport.suggestedFilename()).toMatch(/nyayamitra-matter-.*\.json/);

  await page.locator("#main-content").getByRole("link", { name: "Assistant" }).click();
  await page.getByLabel("Save this conversation to the selected matter").check();
  await page.getByLabel("Describe your question in your own words").fill("Fictional workspace question");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText(/I couldn't verify an answer from the reviewed official sources/)).toBeVisible();

  await page.getByRole("link", { name: "Matter workspace" }).click();
  await expect(page.getByRole("heading", { name: "Saved conversations" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Continue conversation" })).toBeVisible();
  await page.getByRole("link", { name: "Create a draft" }).click();
  await page.getByLabel(/Applicant name/).fill("Fictional User");
  await page.getByLabel(/Applicant address/).fill("Fictional address");
  await page.getByLabel(/Receiving authority or department/).fill("Fictional authority");
  await page.getByLabel(/Information requested/).fill("Fictional request description");
  const draftFormIsValid = await page.getByRole("button", { name: "Save draft" }).evaluate(
    (button) => button.closest("form")?.checkValidity(),
  );
  expect(draftFormIsValid).toBe(true);
  const draftResponse = page.waitForResponse((response) =>
    response.url().endsWith("/api/v1/drafts") && response.request().method() === "POST",
  );
  const saveDraftButton = page.getByRole("button", { name: "Save draft" });
  await saveDraftButton.focus();
  await saveDraftButton.press("Enter");
  expect((await draftResponse).status()).toBe(201);
  await expect(page.getByText(/Required fields are complete/)).toBeVisible();

  await page.goto("/matters");
  await expect(page.getByRole("link", { name: matterTitle })).toBeVisible();
  await page.getByRole("link", { name: matterTitle }).click();
  await page.getByLabel("Action or next step").fill("Review fictional draft");
  await page.getByRole("button", { name: "Add checklist item" }).click();
  await page.getByLabel("Status").selectOption("in_progress");
  await page.getByLabel("Notes").fill("Fictional checklist note");
  await page.getByLabel("Reference number").fill("DEMO-123");
  await page.getByRole("button", { name: "Save checklist item" }).click();
  await page.getByLabel("Note (use fictional details)").fill("Fictional matter note");
  await page.getByRole("button", { name: "Save note" }).click();
  await expect(page.getByText("Fictional matter note")).toBeVisible();

  await page.goto("/legal-aid");
  await page.getByLabel("State or territory").fill("Andhra Pradesh");
  await page.getByRole("button", { name: "Search directory" }).click();
  await expect(page.getByText(/No verified local entries match these filters/)).toBeVisible();
});

test("accessibility preferences persist and low-bandwidth mode keeps the hero static", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await page.goto("/settings");
  await page.getByLabel("Language", { exact: true }).selectOption("te");
  await page.getByLabel("అక్షరాల పరిమాణం").selectOption("extra-large");
  await page.getByLabel("కదలికలు, యానిమేషన్ తగ్గించండి").check();
  await page.getByLabel(/తక్కువ బ్యాండ్విడ్త్ మోడ్/).check();
  await page.reload();

  await expect(page.getByLabel("అక్షరాల పరిమాణం")).toHaveValue("extra-large");
  await expect(page.getByLabel("కదలికలు, యానిమేషన్ తగ్గించండి")).toBeChecked();
  await expect(page.getByLabel(/తక్కువ బ్యాండ్విడ్త్ మోడ్/)).toBeChecked();
  await expect(page.getByRole("heading", { name: "సులభమైన పదకోశం" })).toBeVisible();
  const accessibility = await new AxeBuilder({ page }).analyze();
  expect(accessibility.violations.filter((violation) => violation.impact === "critical")).toEqual([]);
  expect(accessibility.violations.filter((violation) => violation.id === "color-contrast")).toEqual([]);
  const hasNoHorizontalOverflow = await page.evaluate(
    () => document.documentElement.scrollWidth <= document.documentElement.clientWidth,
  );
  expect(hasNoHorizontalOverflow).toBe(true);

  await page.goto("/");
  await expect(page.getByTestId("hero-static-fallback")).toBeVisible();
  await expect(page.locator(".hero-canvas canvas")).toHaveCount(0);
});

test("keyboard-only users can submit chat, intake, and a draft", async ({ page }) => {
  await page.goto("/assistant");
  const voiceInput = page.getByRole("button", { name: "Start voice input" });
  await expect(voiceInput).toBeDisabled();
  await expect(page.getByText(/browser or its provider may process audio/)).toBeVisible();
  await page.getByLabel(/I agree to use browser speech input/).check();
  const hasSpeechRecognition = await page.evaluate(
    () => "SpeechRecognition" in window || "webkitSpeechRecognition" in window,
  );
  if (hasSpeechRecognition) await expect(voiceInput).toBeEnabled();
  else await expect(voiceInput).toBeDisabled();
  await page.getByLabel("Describe your question in your own words").fill("Fictional keyboard-only question");
  const send = page.getByRole("button", { name: "Send" });
  await send.focus();
  const chatResponse = page.waitForResponse((response) =>
    response.url().endsWith("/api/v1/chat") && response.request().method() === "POST",
  );
  await send.press("Enter");
  expect((await chatResponse).status()).toBe(200);
  await expect(page.getByText(/I couldn't verify an answer from the reviewed official sources/)).toBeVisible();

  await page.goto("/intake");
  await page.getByLabel(/What happened/).fill("Fictional keyboard-only intake");
  await page.getByLabel(/this demo saves the information/i).check();
  const createMatter = page.getByRole("button", { name: "Create matter" });
  await createMatter.focus();
  await createMatter.press("Enter");
  await expect(page.getByRole("link", { name: "Open workspace" })).toBeVisible();

  await page.goto("/drafts");
  await page.getByLabel(/Applicant name/).fill("Fictional keyboard user");
  await page.getByLabel(/Applicant address/).fill("Fictional address");
  await page.getByLabel(/Receiving authority or department/).fill("Fictional authority");
  await page.getByLabel(/Information requested/).fill("Fictional records description");
  const saveDraft = page.getByRole("button", { name: "Save draft" });
  await saveDraft.focus();
  const draftResponse = page.waitForResponse((response) =>
    response.url().endsWith("/api/v1/drafts") && response.request().method() === "POST",
  );
  await saveDraft.press("Enter");
  expect((await draftResponse).status()).toBe(201);
  await expect(page.getByText(/Required fields are complete/)).toBeVisible();
});

test("privacy settings let users revoke consent and delete a matter", async ({ page }) => {
  const matterTitle = `Fictional privacy test ${Date.now()}`;
  await page.goto("/intake");
  await page.getByLabel(/What happened/).fill(matterTitle);
  await page.getByLabel(/this demo saves the information/i).check();
  await page.getByRole("button", { name: "Create matter" }).click();
  await expect(page.getByRole("link", { name: "Open workspace" })).toBeVisible();
  await page.goto("/settings");
  await expect(page.getByRole("link", { name: matterTitle })).toBeVisible();

  const consentCreated = await page.evaluate(async () => {
    const response = await fetch("http://127.0.0.1:8000/api/v1/consents", {
      method: "POST",
      headers: {
        Authorization: "Bearer e2e-test-access-token",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ purpose: "document_upload", scope: "upload_and_store" }),
    });
    if (!response.ok) throw new Error("Consent fixture could not be created.");
    return response.json();
  });
  expect(consentCreated.id).toBeTruthy();
  await page.reload();
  const matterRow = page.getByRole("listitem").filter({ hasText: matterTitle });
  const [matterExport] = await Promise.all([
    page.waitForEvent("download"),
    matterRow.getByRole("button", { name: "Export JSON" }).click(),
  ]);
  expect(matterExport.suggestedFilename()).toMatch(/nyayamitra-matter-.*\.json/);
  const revokeButton = page.getByRole("button", { name: "Revoke consent" }).first();
  await revokeButton.click();
  await expect(page.getByRole("status").filter({ hasText: "Consent revoked." })).toBeVisible();
  await expect(page.getByRole("listitem").filter({ hasText: /Document upload and storage.*Revoked/ })).toBeVisible();

  page.on("dialog", (dialog) => dialog.accept());
  await matterRow.getByRole("button", { name: "Delete" }).click();
  await expect(page.getByRole("link", { name: matterTitle })).toHaveCount(0);
  await expect(page.getByRole("status").filter({ hasText: "deleted" })).toBeVisible();
});
