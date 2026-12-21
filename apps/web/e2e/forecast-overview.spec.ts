import { expect, test } from "@playwright/test";

const marina = {
  beach_id: "tn_001",
  name: "Marina Beach",
  persona: "swim",
  source: "open-meteo",
  available: true,
  now: {
    time: "Mon 20:00", status: "open", reason: "wave 0.4m",
    wave_height_m: 0.42, wave_period_s: 8, wind_speed_kmh: 12, uv_index: 2, temperature_c: 28,
    onshore: false, sea_level_m: null, clock_aligned: true,
  },
  score: { score: 80, category: "SAFE", label: "Favourable forecast", color: "#0ea5e9" },
  quality: { status: "CURRENT", provider: "open-meteo", official_advisory: "unavailable" },
  official_links: [],
  windows: [],
  sea_level_lows: [],
};
const cors = { "Access-Control-Allow-Origin": "*" };

test("dashboard requests one chosen forecast and never substitutes a catalog or stale reading", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 820 });
  const requested: string[] = [];
  let marinaChecks = 0;
  await page.route("**/api/live/**", async (route) => {
    const id = new URL(route.request().url()).pathname.split("/").pop() || "";
    requested.push(id);
    const body = id === "tn_001" ? {
      ...marina,
      stale: ++marinaChecks > 1,
      quality: { ...marina.quality, status: marinaChecks > 1 ? "STALE" : "CURRENT" },
    } : { ...marina, beach_id: id, available: false, score: null, quality: { status: "UNAVAILABLE" } };
    await route.fulfill({ json: body, headers: cors });
  });
  await page.goto("/dashboard");
  const panel = page.getByRole("region", { name: "Forecast overview" });
  await expect(panel.getByRole("combobox", { name: "Beach to check" })).toHaveValue("tn_001");
  await expect(panel.getByRole("button", { name: "Check forecast" })).toBeInViewport();
  expect(requested).toEqual([]);
  await panel.getByRole("button", { name: "Check forecast" }).click();
  await expect(panel.getByText("0.42 m", { exact: true })).toBeVisible();
  await expect(panel.getByText(/modelled readings, not observed/i)).toBeVisible();
  await expect(panel.getByRole("link", { name: /INCOIS High Wave/ })).toHaveAttribute("href", "https://incois.gov.in/site/services/hwa.jsp");
  expect(requested).toEqual(["tn_001"]);

  await panel.getByRole("button", { name: "Refresh forecast" }).click();
  await expect(panel.getByText("No current forecast.", { exact: true })).toBeVisible();
  await expect(panel.getByText("0.42 m", { exact: true })).toHaveCount(0);

  await panel.getByRole("combobox", { name: "Beach to check" }).selectOption("ka_003");
  await expect(panel.getByRole("link", { name: "View hourly forecast" })).toHaveAttribute("href", "/beach/ka_003");
  await panel.getByRole("button", { name: "Check forecast" }).click();
  await expect(panel.getByText("Forecast unavailable.", { exact: true })).toBeVisible();
  await expect(panel.getByText("0.42 m", { exact: true })).toHaveCount(0);
  await expect(panel.getByText(/Missing advisories aren.t an all-clear/)).toBeVisible();
  expect(requested).toEqual(["tn_001", "tn_001", "ka_003"]);
});

test("hourly beach report clears the old activity score when the next forecast request fails", async ({ page }) => {
  await page.setViewportSize({ width: 768, height: 900 });
  await page.route("**/api/live/**", async (route) => {
    const persona = new URL(route.request().url()).searchParams.get("persona");
    if (persona === "kids") {
      await route.fulfill({ status: 503, body: "", headers: cors });
    } else {
      await route.fulfill({ json: marina, headers: cors });
    }
  });
  await page.goto("/beach/tn_001");
  await expect(page.getByText("Live Warden score")).toBeVisible();
  await page.getByRole("group", { name: "Forecast activity" }).getByRole("button", { name: "kids" }).click();
  await expect(page.getByText("Forecast unavailable", { exact: true })).toBeVisible();
  await expect(page.getByText("Live Warden score")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Retry forecast" })).toBeVisible();
});

test("compare does not present an old or unaligned report as the current wave forecast", async ({ page }) => {
  await page.setViewportSize({ width: 1024, height: 800 });
  await page.route("**/api/compare?**", async (route) => {
    const persona = new URL(route.request().url()).searchParams.get("persona");
    if (persona === "kids") {
      await route.fulfill({ status: 503, headers: cors, body: "" });
      return;
    }
    await route.fulfill({ json: { beaches: [
      { ...marina, id: "tn_001", state: "Tamil Nadu" },
      { ...marina, id: "ka_003", name: "Kudle Beach", state: "Karnataka", now: { ...marina.now, wave_height_m: 0.1, clock_aligned: false } },
    ] }, headers: cors });
  });
  await page.goto("/compare?ids=tn_001,ka_003");
  const table = page.getByRole("table");
  await expect(table.getByRole("row").filter({ hasText: "Marina Beach" })).toContainText("0.42 m");
  const stale = table.getByRole("row").filter({ hasText: "Kudle Beach" });
  await expect(stale).toContainText("No current forecast. No score.");
  await expect(stale).not.toContainText("0.1 m");
  await expect(page.getByText(/at least two beaches need a current wave forecast/i)).toBeVisible();
  await page.getByRole("button", { name: "kids", exact: true }).click();
  await expect(page.getByText("Forecast comparison unavailable. No current score.")).toBeVisible();
  await expect(table).toHaveCount(0);
});
