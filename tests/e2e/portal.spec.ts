import { test, expect, Page } from '@playwright/test';

// ============================================================================
// ESP Command Portal E2E tests.
// These run against a dashboard instance started with --demo so they are
// hardware-independent. The demo loop streams the same telemetry the firmware
// emits, and submit_command() answers synthetic replies in demo mode.
// ============================================================================

const ARTIFACTS_DIR = 'artifacts';

async function takeScreenshot(page: Page, name: string) {
  const path = `${ARTIFACTS_DIR}/${name}.png`;
  await page.screenshot({ path, fullPage: true });
  console.log(`Screenshot: ${path}`);
}

async function runPortalCommand(page: Page, command: string): Promise<{ lines: string[]; done: boolean }> {
  const queued = await page.request.post('/api/command', {
    data: { command },
  });
  expect(queued.ok()).toBeTruthy();
  const body = await queued.json();
  expect(body.ok).toBeTruthy();
  for (let attempt = 0; attempt < 50; ++attempt) {
    const poll = await page.request.get(`/api/command/result?id=${body.id}`);
    const result = await poll.json();
    if (result.ok && result.done) return result;
    await page.waitForTimeout(100);
  }
  throw new Error(`command ${command} never finished`);
}

test.describe.serial('DFIS 26MSDFR022 - ESP command portal', () => {
  test('P1. Portal UI elements are present', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');

    // The portal heading and all quick buttons exist
    await expect(page.locator('h2', { hasText: 'ESP command portal' })).toBeVisible();
    for (const cmd of ['STATUS', 'HEALTH', 'PINS', 'I2CSCAN', 'LDR DARK', 'LDR LIGHT',
                       'LDR APPLY', 'LDR STATUS', 'ANCHORJSON']) {
      await expect(page.locator(`button[data-cmd="${cmd}"]`)).toBeVisible();
    }
    await expect(page.locator('#syncClockBtn')).toBeVisible();
    await expect(page.locator('#cmdInput')).toBeVisible();
    await expect(page.locator('#cmdSendBtn')).toBeVisible();
    await expect(page.locator('#cmdOut')).toBeVisible();

    await takeScreenshot(page, 'p1-portal-ui');
  });

  test('P2. STATUS command round trip via UI button', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');

    await page.locator('button[data-cmd="STATUS"]').click();

    // The portal output shows the echoed command and a STATE= reply
    await expect(page.locator('#cmdOut')).toContainText('> STATUS', { timeout: 10000 });
    await expect(page.locator('#cmdOut')).toContainText(/STATE=\S+/);

    await takeScreenshot(page, 'p2-status-roundtrip');
  });

  test('P3. LDR calibration buttons produce replies', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');

    for (const cmd of ['LDR DARK', 'LDR LIGHT', 'LDR APPLY']) {
      await page.locator(`button[data-cmd="${cmd}"]`).click();
      await expect(page.locator('#cmdOut')).toContainText(`> ${cmd}`, { timeout: 10000 });
      // Wait for the round trip to finish before the next click: the portal
      // serialises commands, so a click while busy would be dropped.
      await expect(page.locator('#cmdOut')).toContainText(
        `[demo] ${cmd} answered without hardware`, { timeout: 10000 });
    }
    // LDR APPLY demo reply contains the threshold line
    await expect(page.locator('#cmdOut')).toContainText(/LDR_APPLY=PASS/);

    await takeScreenshot(page, 'p3-ldr-calibration');
  });

  test('P4. Custom command input works', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');

    await page.locator('#cmdInput').fill('HEALTH');
    await page.locator('#cmdSendBtn').click();

    await expect(page.locator('#cmdOut')).toContainText('> HEALTH', { timeout: 10000 });
    await expect(page.locator('#cmdOut')).toContainText(/HEALTH REED=/);
  });

  test('P5. Non-whitelisted command is rejected', async ({ page }) => {
    const response = await page.request.post('/api/command', {
      data: { command: 'MAKE COFFEE' },
    });
    expect(response.ok()).toBeTruthy();
    const body = await response.json();
    expect(body.ok).toBeFalsy();
    expect(body.error).toContain('not allowed');
  });

  test('P6. Demo telemetry populates custody stage and sensor cards', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');

    // Demo loop emits STAGE=SEALED so the stage pill shows the custody state
    await expect(page.locator('#stage')).toHaveText('SEALED', { timeout: 15000 });
    // Evidence switches show the full mask
    await expect(page.locator('#switches')).toContainText('1111', { timeout: 15000 });
    // RTC time is populated by the synthetic CUSTODY_RTC_TIME line
    await expect(page.locator('#rtc')).not.toContainText('UNKNOWN', { timeout: 15000 });

    await takeScreenshot(page, 'p6-demo-telemetry-populated');
  });

  test('P7. Command result API returns unknown id cleanly', async ({ page }) => {
    const response = await page.request.get('/api/command/result?id=99999');
    expect(response.ok()).toBeTruthy();
    const body = await response.json();
    expect(body.ok).toBeFalsy();
    expect(body.error).toContain('unknown command id');
  });
});
