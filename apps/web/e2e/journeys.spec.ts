import { execFileSync } from "child_process";
import path from "path";
import { expect, test, type APIRequestContext, type Page } from "@playwright/test";

const API = "http://127.0.0.1:8000";
const WIDTHS = [360, 390, 430, 768, 1024, 1440];

function seedProposal(itineraryId: string, signature: string) {
  const api = path.resolve(__dirname, "../../api");
  const python = process.platform === "win32"
    ? path.join(api, "venv", "Scripts", "python.exe")
    : "python";
  execFileSync(python, [path.resolve(__dirname, "seed_proposal.py"), itineraryId, signature], {
    cwd: api,
    env: { ...process.env, PERSISTENCE: "file", SENTINEL_EMBEDDED: "false", GROQ_API_KEY: "" },
    stdio: "pipe",
  });
}

async function openSession(request: APIRequestContext) {
  const response = await request.post(`${API}/api/sessions`);
  expect(response.ok()).toBeTruthy();
  return response.json() as Promise<{ session_id: string; token: string }>;
}

function headers(session: { session_id: string; token: string }) {
  return {
    "X-Session-Id": session.session_id,
    "X-Session-Token": session.token,
    "Content-Type": "application/json",
  };
}

async function familyPlan(request: APIRequestContext, title: string) {
  const session = await openSession(request);
  const response = await request.post(`${API}/api/itinerary`, {
    headers: headers(session),
    data: { title, destination: "Kudle Beach", days: 2, interests: ["family"] },
  });
  expect(response.ok()).toBeTruthy();
  const plan = await response.json();
  return { session, plan };
}

async function signIn(page: Page, session: { session_id: string; token: string }) {
  await page.addInitScript((value) => {
    localStorage.setItem("shorecast_session", value.session_id);
    localStorage.setItem("shorecast_session_token", value.token);
  }, session);
}

async function sendChat(page: Page, text: string) {
  await expect(page.getByText(/live ·/i)).toBeVisible();
  const box = page.getByPlaceholder("Ask about any Indian beach...");
  await box.fill(text);
  const send = page.getByRole("button", { name: "Send" });
  await expect(send).toBeEnabled();
  await send.click();
}

test.describe("layout", () => {
  for (const width of WIDTHS) {
    test(`pages fit ${width}px`, async ({ page }) => {
      const errors: string[] = [];
      page.on("pageerror", (error) => errors.push(String(error)));
      await page.setViewportSize({ width, height: 800 });
      for (const route of ["/dashboard", "/compare", "/itinerary", "/chat", "/emergency"]) {
        await page.goto(route);
        await expect(page.locator("body")).toBeVisible();
        const overflow = await page.evaluate(() => (
          document.documentElement.scrollWidth - document.documentElement.clientWidth
        ));
        expect(overflow).toBeLessThanOrEqual(8);
      }
      expect(errors).toEqual([]);
    });
  }
});

test("map popup keeps the catalog number separate from today's forecast", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 800 });
  await page.goto("/dashboard");
  await page.waitForFunction(() => {
    const map = (window as unknown as { __shorecastMap?: { isStyleLoaded?: () => boolean } }).__shorecastMap;
    return Boolean(map?.isStyleLoaded?.());
  });
  await page.evaluate(() => {
    const map = (window as unknown as { __shorecastMap: { jumpTo: (camera: object) => void } }).__shorecastMap;
    map.jumpTo({ center: [74.3107, 14.5423], zoom: 8 });
  });
  const canvas = page.locator(".maplibregl-canvas");
  await canvas.scrollIntoViewIfNeeded();
  await expect(canvas).toHaveCount(1);
  const point = await page.evaluate(async () => {
    const map = (window as unknown as {
      __shorecastMap: {
        jumpTo: (camera: object) => void;
        once: (event: string, cb: () => void) => void;
        project: (lngLat: [number, number]) => { x: number; y: number };
        queryRenderedFeatures: (geometry?: unknown, options?: object) => Array<{ properties?: { id?: string; name?: string }; geometry: { coordinates: [number, number] } }>;
      };
    }).__shorecastMap;
    await new Promise<void>((resolve) => {
      map.once("idle", () => resolve());
      map.jumpTo({ center: [74.3107, 14.5423], zoom: 10 });
    });
    const hits = map.queryRenderedFeatures(undefined, { layers: ["beach-circles"] })
      .filter((feature) => feature.properties?.id === "ka_003" || feature.properties?.name === "Kudle Beach");
    const coords = hits[0]?.geometry.coordinates || [74.3107, 14.5423];
    const projected = map.project(coords as [number, number]);
    return { x: projected.x, y: projected.y, hits: hits.length };
  });
  expect(point.hits).toBeGreaterThan(0);
  await canvas.click({ position: { x: point.x, y: point.y } });
  const popup = page.locator(".maplibregl-popup");
  await expect(popup).toContainText("Catalog");
  await expect(popup).toContainText("not today's forecast");
  await expect(popup).not.toContainText("Loading live data");
});

test("compare shows two live forecasts without calling a catalog pin a clearance", async ({ page }) => {
  await page.setViewportSize({ width: 1024, height: 800 });
  await page.goto("/compare");
  const search = page.getByLabel("Add a beach");
  await search.fill("Kudle");
  await page.getByRole("button", { name: /Kudle Beach · Karnataka/ }).click();
  await search.fill("Marina");
  await page.getByRole("button", { name: /Marina Beach · Tamil Nadu/ }).click();
  await expect(page.getByText("Kudle Beach").first()).toBeVisible();
  await expect(page.getByText("Marina Beach").first()).toBeVisible();
  await expect(page.getByText(/Forecast unavailable|favourable forecast|mixed forecast|unfavourable forecast|incomplete forecast|No score|not a swimming clearance/).first()).toBeVisible({ timeout: 40_000 });
});

test("family chat remembers the beach", async ({ page }) => {
  test.setTimeout(180_000);
  await page.setViewportSize({ width: 390, height: 800 });
  await page.goto("/chat");
  await expect(page.getByText(/live ·/i)).toBeVisible();
  await sendChat(page, "Plan a 3 day family trip to Kudle Beach");
  await expect(page.getByText(/Kudle/).last()).toBeVisible({ timeout: 80_000 });
  await expect(page.getByText(/not an official advisory|No safety score|did not come back/).first()).toBeVisible();
  await sendChat(page, "What about tomorrow there?");
  await expect(page.getByText(/Still Kudle/).last()).toBeVisible({ timeout: 90_000 });
});

test("a refused forecast is not shown as a clearance", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.route("**/api/chat**", async (route) => {
    const headers = { ...route.request().headers(), "x-shorecast-upstream": "refuse" };
    await route.continue({ headers });
  });
  await page.goto("/chat");
  await sendChat(page, "Is Kudle Beach good for a family visit today?");
  await expect(page.getByText(/forecast unavailable/i).first()).toBeVisible({ timeout: 40_000 });
  await expect(page.getByText(/no score invented/i).first()).toBeVisible();
  await expect(page.getByText(/favourable forecast|\/100/)).toHaveCount(0);
});

test("accept applies one proposal and does not stack a repeat", async ({ page, request }) => {
  const { session, plan } = await familyPlan(request, "Accept Kudle");
  seedProposal(plan.id, "e2e-accept");
  seedProposal(plan.id, "e2e-accept");
  const pending = await (await request.get(`${API}/api/itinerary/${plan.id}`, { headers: headers(session) })).json();
  expect(pending.pending_proposal.affected_item_ids.length).toBeGreaterThan(0);
  await signIn(page, session);
  await page.setViewportSize({ width: 390, height: 800 });
  await page.goto("/itinerary");
  await page.getByText("Accept Kudle").click();
  await page.getByRole("button", { name: "Accept", exact: true }).click();
  await expect(page.getByText("RESCHEDULED").first()).toBeVisible();
  const revised = await (await request.get(`${API}/api/itinerary/${plan.id}`, { headers: headers(session) })).json();
  expect(revised.pending_proposal).toBeNull();
  expect(revised.mutations.length).toBe(pending.pending_proposal.affected_item_ids.length);
  expect(revised.days.length).toBe(plan.days.length);
});

test("keep original leaves the saved days unchanged", async ({ page, request }) => {
  const { session, plan } = await familyPlan(request, "Keep Kudle");
  seedProposal(plan.id, "e2e-keep");
  await signIn(page, session);
  await page.setViewportSize({ width: 768, height: 900 });
  await page.goto("/itinerary");
  await page.getByText("Keep Kudle").click();
  await page.getByRole("button", { name: "Keep original" }).click();
  await expect(page.getByText("ACTIVE")).toBeVisible();
  await expect(page.getByText("Forecast threshold crossed")).toHaveCount(0);
  const kept = await (await request.get(`${API}/api/itinerary/${plan.id}`, { headers: headers(session) })).json();
  expect(kept.days).toEqual(plan.days);
  expect(kept.mutations).toEqual([]);
  expect(kept.status).toBe("active");
});

test("two browsers do not see each other's plans", async ({ browser }) => {
  const left = await browser.newContext();
  const right = await browser.newContext();
  const leftPage = await left.newPage();
  const rightPage = await right.newPage();
  const session = await openSession(leftPage.request);
  const created = await leftPage.request.post(`${API}/api/itinerary`, {
    headers: headers(session),
    data: { title: "Only the first browser", destination: "Kudle Beach", days: 1, interests: ["family"] },
  });
  expect(created.ok()).toBeTruthy();
  await signIn(leftPage, session);
  await leftPage.goto("/itinerary");
  await expect(leftPage.getByText("Only the first browser")).toBeVisible();
  await rightPage.goto("/itinerary");
  await expect(rightPage.getByText("Only the first browser")).toHaveCount(0);
  await left.close();
  await right.close();
});

test("the live socket reconnects with a new ticket", async ({ page }) => {
  await page.setViewportSize({ width: 430, height: 800 });
  await page.goto("/chat");
  await expect(page.getByText(/live ·/i)).toBeVisible();
  await page.context().setOffline(true);
  await page.evaluate(() => window.dispatchEvent(new Event("offline")));
  await expect(page.getByText(/connecting/i)).toBeVisible();
  await page.context().setOffline(false);
  await page.evaluate(() => window.dispatchEvent(new Event("online")));
  await expect(page.getByText(/live ·/i)).toBeVisible({ timeout: 20_000 });
});

test("log out deletes the session", async ({ page, request }) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await page.goto("/chat");
  await expect(page.getByText(/live ·/i)).toBeVisible();
  const old = await page.evaluate(() => ({
    id: localStorage.getItem("shorecast_session") || "",
    token: localStorage.getItem("shorecast_session_token") || "",
  }));
  expect(old.id.length).toBeGreaterThan(8);
  await page.getByRole("button", { name: "Log out" }).click();
  await expect(page).toHaveURL(/dashboard/);
  const history = await request.get(`${API}/api/sessions/history`, {
    headers: { "X-Session-Id": old.id, "X-Session-Token": old.token },
  });
  expect(history.status()).toBe(401);
});
