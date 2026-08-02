import { expect, test, type Page } from "@playwright/test";

const backendUrl = process.env.PLAYWRIGHT_BACKEND_URL ?? "http://localhost:8000";

async function signIn(page: Page, email: string) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page).toHaveURL("/");
}

test("builds, runs, deploys, and invokes a workflow", async ({ page }) => {
  await signIn(page, `browser-${Date.now()}@example.com`);
  const created = await page.request.post(`${backendUrl}/api/agents`, {
    data: {
      name: `Browser workflow ${Date.now()}`,
      workflowJson: {
        nodes: [
          { id: "input-1", type: "input", position: { x: 0, y: 0 }, config: { variableName: "value" } },
          { id: "tool-1", type: "tool", position: { x: 250, y: 0 }, config: { tool: "calculator", expression: "{value} * 2" } },
          { id: "output-1", type: "output", position: { x: 500, y: 0 }, config: {} },
        ],
        edges: [
          { id: "edge-1", source: "input-1", target: "tool-1" },
          { id: "edge-2", source: "tool-1", target: "output-1" },
        ],
      },
    },
  });
  expect(created.ok()).toBeTruthy();
  const agent = await created.json() as { id: string };

  try {
    await page.goto(`/agents/${agent.id}`);
    await expect(page.getByText("0 workflow issues")).toHaveCount(0);
    await page.getByRole("link", { name: "Test workflow" }).click();
    await page.getByLabel("Test input").fill("21");
    await page.getByRole("button", { name: "Run workflow" }).click();
    await expect(page.locator("pre").filter({ hasText: "42" }).first()).toBeVisible();
    await page.getByRole("link", { name: "Builder" }).click();
    await page.getByRole("button", { name: "Deploy", exact: true }).click();
    await expect(page.getByText("Immutable deployment")).toBeVisible();
    await page.getByPlaceholder("Enter deployment input").fill("7");
    await page.getByRole("button", { name: "Invoke deployment" }).click();
    await expect(page.locator("pre").filter({ hasText: "14" }).last()).toBeVisible();
    await page.goto(`/agents/${agent.id}/deployments`);
    await expect(page.getByRole("heading", { name: "Deployment management" })).toBeVisible();
    await page.getByRole("link", { name: "active", exact: true }).click();
    await expect(page.getByText("1 matching deployments")).toBeVisible();
    page.once("dialog", (dialog) => dialog.accept());
    await page.getByRole("button", { name: "Deactivate" }).click();
    await expect(page.getByText("inactive", { exact: true })).toBeVisible();
    await page.goto(`/agents/${agent.id}/executions`);
    await expect(page.getByRole("heading", { name: "Execution history" })).toBeVisible();
    await page.getByRole("link", { name: "completed", exact: true }).click();
    await expect(page.getByText("2 matching executions")).toBeVisible();
    await page.getByRole("link", { name: /View details/ }).first().click();
    await expect(page.getByText("Execution details", { exact: true })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Node execution steps" })).toBeVisible();
    await expect(page.getByRole("heading", { name: /tool-1/ })).toBeVisible();
  } finally {
    await page.request.delete(`${backendUrl}/api/agents/${agent.id}`);
  }
});

test("shows actionable validation for an empty workflow", async ({ page }) => {
  await signIn(page, `validation-${Date.now()}@example.com`);
  await page.goto("/agents/new");
  await page.getByLabel("Agent name").fill(`Invalid workflow ${Date.now()}`);
  await page.getByRole("button", { name: "Create agent" }).click();
  await expect(page).toHaveURL("/");
  const card = page.getByRole("link", { name: /Invalid workflow/ }).first();
  const href = await card.getAttribute("href");
  await card.click();
  await expect(page.getByText("Workflow must contain exactly one Input node")).toBeVisible();
  await expect(page.getByText("Workflow must contain at least one Output node")).toBeVisible();
  await expect(page.getByText("Test workflow")).toHaveAttribute("title", "Resolve workflow issues before testing");
  if (href) {
    const agentId = href.split("/").pop();
    await page.request.delete(`${backendUrl}/api/agents/${agentId}`);
  }
});
