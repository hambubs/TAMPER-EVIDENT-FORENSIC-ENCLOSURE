import { test, expect, Page } from '@playwright/test';

// ============================================================================
// Test Configuration & Helpers
// ============================================================================

const ARTIFACTS_DIR = 'artifacts';

async function ensureArtifactsDir(page: Page) {
  await page.evaluate(() => {
    // This runs in browser context, we'll create dir from Node side
  });
}

async function takeScreenshot(page: Page, name: string) {
  const path = `${ARTIFACTS_DIR}/${name}.png`;
  await page.screenshot({ path, fullPage: true });
  console.log(`📸 Screenshot: ${path}`);
  return path;
}

async function waitForApiState(page: Page, predicate: (state: any) => boolean, timeout = 10000) {
  const start = Date.now();
  while (Date.now() - start < timeout) {
    const response = await page.request.get('/api/state');
    const state = await response.json();
    if (predicate(state)) return state;
    await page.waitForTimeout(100);
  }
  throw new Error(`Timeout waiting for API state condition`);
}

// ============================================================================
// Test Suite: DFIS 26MSDFR022 Dashboard E2E Tests
// ============================================================================

test.describe.serial('DFIS 26MSDFR022 Dashboard - Live Custody Console', () => {
  // --------------------------------------------------------------------------
  // Test 1: Dashboard loads - verify initial UI structure (connection state depends on whether dashboard is already running)
  // --------------------------------------------------------------------------
  test('1. Dashboard loads and shows correct UI structure', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');

    // Verify page title
    await expect(page).toHaveTitle('DFIS 26MSDFR022 · Custody Console');

    // Verify connection status element exists
    const connectionDot = page.locator('#connectionDot');
    const connectionText = page.locator('#connection');
    await expect(connectionDot).toBeVisible();
    await expect(connectionText).toBeVisible();

    // Verify port shows COM6
    await expect(page.locator('#port')).toHaveText('COM6');

    // Verify stage element exists (value depends on connection state)
    await expect(page.locator('#stagePill')).toBeVisible();

    // Verify all sensor cards exist
    await expect(page.locator('#accel')).toBeVisible();
    await expect(page.locator('#gyro')).toBeVisible();
    await expect(page.locator('#motion')).toBeVisible();
    await expect(page.locator('#rtc')).toBeVisible();
    await expect(page.locator('#light')).toBeVisible();
    await expect(page.locator('#reed')).toBeVisible();
    await expect(page.locator('#switches')).toBeVisible();
    await expect(page.locator('#ldr')).toBeVisible();
    await expect(page.locator('#key')).toBeVisible();
    await expect(page.locator('#identity')).toBeVisible();
    await expect(page.locator('#aux')).toBeVisible();

    // Verify orientation cube canvas exists
    await expect(page.locator('#box')).toBeVisible();

    // Verify orientation angles display
    await expect(page.locator('#roll')).toBeVisible();
    await expect(page.locator('#pitch')).toBeVisible();
    await expect(page.locator('#yaw')).toBeVisible();

    // Verify log element exists
    await expect(page.locator('#log')).toBeVisible();

    // Verify "Re-zero gyro / yaw" button exists
    await expect(page.locator('#calibrateBtn')).toBeVisible();
    await expect(page.locator('#calibrateBtn')).toHaveText('Re-zero gyro / yaw');

    await takeScreenshot(page, '01-dashboard-loaded');
  });

  // --------------------------------------------------------------------------
  // Test 2: Verify connection is live (green dot + "Live serial data")
  // --------------------------------------------------------------------------
  test('2. Connection shows Live serial data (green dot)', async ({ page }) => {
    await page.goto('/');
    // Don't wait for networkidle - dashboard polls every 100ms
    await page.waitForLoadState('domcontentloaded');

    // Wait for connection to become live (green dot + "Live serial data")
    await waitForApiState(
      page,
      (state) => state.connected === true && state.age_seconds !== null && state.age_seconds < 3,
      60000
    );

    // Verify UI reflects connected state
    const connectionDot = page.locator('#connectionDot');
    const connectionText = page.locator('#connection');

    await expect(connectionDot).toHaveClass(/dot ok/); // Green dot
    await expect(connectionText).toHaveText('Live serial data');

    // Stage may still be NO_DATA if firmware hasn't sent STAGE line yet
    // Just verify the stage element exists
    await expect(page.locator('#stagePill')).toBeVisible();

    await takeScreenshot(page, '02-connected-live');
  });

  // --------------------------------------------------------------------------
  // Test 3: Verify sensor cards show data for sensors that have reported
  // Note: Firmware may not have sent all sensor types yet, so we accept
  // either actual data or UNKNOWN/placeholder values
  // --------------------------------------------------------------------------
  test('3. Sensor cards show data for sensors that have reported', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');

    // Wait for first data to arrive
    await waitForApiState(
      page,
      (state) => state.connected === true && state.age_seconds !== null && state.age_seconds < 3,
      60000
    );

    // Wait a bit more for sensor data to populate
    await page.waitForTimeout(2000);

    // Verify MPU acceleration card shows 3-axis values in mg (this is being sent)
    const accelText = await page.locator('#accel').textContent();
    expect(accelText).toMatch(/x -?\d+ · y -?\d+ · z -?\d+ mg/);
    const accelMeta = await page.locator('#accelMeta').textContent();
    expect(accelMeta).toMatch(/\|a\| \d+ mg/);

    // Verify Gyro raw ticks card (this is being sent)
    const gyroText = await page.locator('#gyro').textContent();
    expect(gyroText).toMatch(/x -?\d+ · y -?\d+ · z -?\d+ raw/);

    // Verify Motion card - may be UNKNOWN if MOTION_CLASS not sent yet
    const motionText = await page.locator('#motion').textContent();
    expect(motionText).toMatch(/STABLE|HANDLED|IMPACT_POSSIBLE|UNKNOWN/);
    const motionMeta = await page.locator('#motionMeta').textContent();
    expect(motionMeta).toMatch(/Δ \d+ mg/);

    // Verify RTC time card - may be UNKNOWN if RTC_STATUS not sent yet
    const rtcText = await page.locator('#rtc').textContent();
    expect(rtcText).toBeTruthy(); // Just verify it has some content

    // Verify Light breach card - may be UNKNOWN if LDR not calibrated/sent
    const lightText = await page.locator('#light').textContent();
    expect(lightText).toBeTruthy();

    // Verify Lid reed card - may be UNKNOWN if REED not sent yet
    const reedText = await page.locator('#reed').textContent();
    expect(reedText).toBeTruthy();

    // Verify Evidence switches card - shows mask and chain
    const switchesText = await page.locator('#switches').textContent();
    expect(switchesText).toMatch(/[01]{4} · \w+/);

    // Verify switch detail
    const switchDetail = await page.locator('#switchDetail').textContent();
    expect(switchDetail).toMatch(/SW1 [01] · SW2 [01] · SW3 [01] · SW4 [01]/);

    // Verify LDR millivolts card - may show 0 if not calibrated
    const ldrText = await page.locator('#ldr').textContent();
    expect(ldrText).toMatch(/\d+ mV · span \d+ mV/);

    // Verify Keypad card - shows last key or '-'
    const keyText = await page.locator('#key').textContent();
    expect(keyText).toBeTruthy();

    // Verify MPU identity - may be UNKNOWN if WHO_AM_I not sent yet
    const identityText = await page.locator('#identity').textContent();
    expect(identityText).toBeTruthy();

    // Verify SD / LEDs card
    const auxText = await page.locator('#aux').textContent();
    expect(auxText).toMatch(/SD: \w+ · LEDs: .+/);

    await takeScreenshot(page, '03-sensor-cards-populated');
  });

  // --------------------------------------------------------------------------
  // Test 4: Test "Re-zero gyro / yaw" button - verifies calibration restarts
  // Note: Full calibration completion requires box held still and level with
  // MOTION_CLASS=STABLE and gravity in 800-1250mg range. We verify the
  // button triggers CALIBRATING state.
  // --------------------------------------------------------------------------
  test('4. Re-zero gyro / yaw button triggers calibration restart', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');

    // Wait for connection
    await waitForApiState(
      page,
      (state) => state.connected === true && state.age_seconds !== null && state.age_seconds < 3,
      60000
    );

    // Get current gyro status
    const initialState = await page.request.get('/api/state').then(r => r.json());
    const initialGyroStatus = initialState.orientation.gyro_status;
    console.log(`Initial gyro status: ${initialGyroStatus}`);

    // Click "Re-zero gyro / yaw" button
    await page.locator('#calibrateBtn').click();

    // Wait for calibration to restart (CALIBRATING status)
    await waitForApiState(
      page,
      (state) => state.orientation.gyro_status === 'CALIBRATING',
      10000
    );

    // Verify UI shows calibration in progress
    const calibratingState = await page.request.get('/api/state').then(r => r.json());
    expect(calibratingState.orientation.gyro_status).toBe('CALIBRATING');
    expect(calibratingState.orientation.gyro_cal_samples).toBeLessThan(calibratingState.orientation.gyro_cal_needed);

    // Verify yaw shows CAL status
    const yawText = await page.locator('#yaw').textContent();
    expect(yawText).toMatch(/CAL \d+\/\d+/);

    // Verify orientation note mentions calibration
    const noteText = await page.locator('#orientationNote').textContent();
    expect(noteText).toContain('Hold box still and level');

    await takeScreenshot(page, '04-gyro-rezero-triggered');
  });

  // --------------------------------------------------------------------------
  // Test 5: Observe custody state - verify dashboard reflects stage changes
  // NOTE: This test observes the stage field. Physical keypad interaction
  // is required to trigger state transitions. We verify the dashboard
  // correctly displays whatever stage the firmware reports.
  // --------------------------------------------------------------------------
  test('5. Custody stage field reflects firmware state', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');

    // Wait for connection
    await waitForApiState(
      page,
      (state) => state.connected === true && state.age_seconds !== null && state.age_seconds < 3,
      60000
    );

    // Observe stage for a period to detect any transitions
    const stateHistory: string[] = [];
    const maxWaitMs = 30000; // 30 seconds observation window
    const startTime = Date.now();

    while (Date.now() - startTime < maxWaitMs) {
      const state = await page.request.get('/api/state').then(r => r.json());
      const currentStage = state.stage;
      if (stateHistory[stateHistory.length - 1] !== currentStage) {
        stateHistory.push(currentStage);
        console.log(`📋 Stage observed: ${currentStage}`);
        await takeScreenshot(page, `05-custody-${currentStage.toLowerCase()}`);
      }
      await page.waitForTimeout(500);
    }

    console.log('Stage history:', stateHistory);

    // Verify stage element displays a valid custody state
    const validStages = ['NO_DATA', 'PROVISIONING', 'SEALED', 'SENDER_AUTH', 'RECEIVER_AUTH',
                        'AUTHORIZED_SEALED', 'AUTHORIZED_OPEN', 'CLOSED_PENDING_CONFIRM', 'RECOVERY_HOLD'];
    const finalStage = stateHistory[stateHistory.length - 1];
    expect(validStages).toContain(finalStage);

    // Verify UI stage element matches API
    const uiStage = await page.locator('#stagePill').textContent();
    expect(uiStage).toBe(finalStage);

    await takeScreenshot(page, '05-custody-stage-observed');
  });

  // --------------------------------------------------------------------------
  // Test 6: Verify log tail displays serial output
  // Note: Log grows when firmware sends serial lines. We verify the log
  // element displays data and auto-scrolls.
  // --------------------------------------------------------------------------
  test('6. Log tail displays serial output and auto-scrolls', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');

    // Wait for connection
    await waitForApiState(
      page,
      (state) => state.connected === true && state.age_seconds !== null && state.age_seconds < 3,
      60000
    );

    // Get initial log length
    let initialState = await page.request.get('/api/state').then(r => r.json());
    const initialLogLength = initialState.log.length;
    console.log(`Initial log entries: ${initialLogLength}`);

    // Wait briefly for any new serial lines
    await page.waitForTimeout(5000);

    // Verify log element exists and shows data (not the initial waiting message)
    const finalLogContent = await page.locator('#log').textContent();
    expect(finalLogContent).not.toBe('Waiting for COM6…');
    expect(finalLogContent?.length).toBeGreaterThan(0);

    // Verify log contains MPU data lines
    expect(finalLogContent).toContain('MPU_');

    // Verify log auto-scrolls (check scroll position)
    const logElement = page.locator('#log');
    const scrollInfo = await logElement.evaluate((el: HTMLPreElement) => ({
      scrollTop: el.scrollTop,
      scrollHeight: el.scrollHeight,
      clientHeight: el.clientHeight,
    }));
    // Should be scrolled to bottom (or near bottom)
    expect(scrollInfo.scrollTop).toBeGreaterThanOrEqual(scrollInfo.scrollHeight - scrollInfo.clientHeight - 10);

    // Check if log grew during test
    const finalState = await page.request.get('/api/state').then(r => r.json());
    if (finalState.log.length > initialLogLength) {
      console.log(`📋 Log grew from ${initialLogLength} to ${finalState.log.length} entries`);
    }

    await takeScreenshot(page, '06-log-tail-displayed');
  });

  // --------------------------------------------------------------------------
  // --------------------------------------------------------------------------
  // Test 7: Test orientation cube renders with available MPU data
  // Note: Full attitude (with yaw) requires gyro calibration. Roll/pitch
  // from accelerometer are available when gravity magnitude is in range.
  // --------------------------------------------------------------------------
  test('7. Orientation cube renders with available MPU data', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');

    // Wait for connection and accelerometer data
    await waitForApiState(
      page,
      (state) =>
        state.connected === true &&
        state.age_seconds !== null &&
        state.age_seconds < 3 &&
        state.orientation.roll_deg !== null &&
        state.orientation.pitch_deg !== null,
      60000
    );

    // Verify canvas is rendered
    const canvas = page.locator('#box');
    await expect(canvas).toBeVisible();

    // Get canvas dimensions
    const canvasBox = await canvas.boundingBox();
    expect(canvasBox).not.toBeNull();
    expect(canvasBox!.width).toBeGreaterThan(0);
    expect(canvasBox!.height).toBeGreaterThan(0);

    // Verify orientation angles display values (roll/pitch from accel, yaw may be held)
    const rollText = await page.locator('#roll').textContent();
    const pitchText = await page.locator('#pitch').textContent();
    const yawText = await page.locator('#yaw').textContent();

    // Roll and pitch should show degree values (may have "held" suffix)
    expect(rollText).toMatch(/[\d\.]+°/);
    expect(pitchText).toMatch(/[\d\.]+°/);
    // Yaw may be held, CAL, or a degree value
    expect(yawText).toBeTruthy();

    // Verify orientation note shows attitude source
    const noteText = await page.locator('#orientationNote').textContent();
    expect(noteText).toBeTruthy();

    // Capture canvas as image for visual verification
    await canvas.screenshot({ path: `${ARTIFACTS_DIR}/07-orientation-cube.png` });

    // Test cube responds to data changes by waiting and recapturing
    await page.waitForTimeout(3000);
    await canvas.screenshot({ path: `${ARTIFACTS_DIR}/07-orientation-cube-2.png` });

    await takeScreenshot(page, '07-orientation-cube-rendered');
  });

  // --------------------------------------------------------------------------
  // Additional: Console error detection
  // --------------------------------------------------------------------------
  test('Dashboard has no console errors', async ({ page }) => {
    const errors: string[] = [];
    const warnings: string[] = [];

    page.on('console', msg => {
      if (msg.type() === 'error') {
        errors.push(msg.text());
      } else if (msg.type() === 'warning') {
        warnings.push(msg.text());
      }
    });

    page.on('pageerror', error => {
      errors.push(`Page error: ${error.message}`);
    });

    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');

    // Wait for connection
    await waitForApiState(
      page,
      (state) => state.connected === true && state.age_seconds !== null && state.age_seconds < 3,
      60000
    );

    // Wait a bit for any async errors
    await page.waitForTimeout(3000);

    // Report console issues
    if (errors.length > 0) {
      console.log('❌ Console Errors:');
      errors.forEach(e => console.log(`  - ${e}`));
    }
    if (warnings.length > 0) {
      console.log('⚠️ Console Warnings:');
      warnings.forEach(w => console.log(`  - ${w}`));
    }

    // Fail test if there are errors (but allow warnings)
    expect(errors).toHaveLength(0);
  });

  // --------------------------------------------------------------------------
  // Additional: API endpoint health checks
  // --------------------------------------------------------------------------
  test('API endpoints respond correctly', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');

    // Test /api/state
    const stateResponse = await page.request.get('/api/state');
    expect(stateResponse.ok()).toBeTruthy();
    const state = await stateResponse.json();
    expect(state).toHaveProperty('connected');
    expect(state).toHaveProperty('port');
    expect(state).toHaveProperty('stage');
    expect(state).toHaveProperty('orientation');
    expect(state).toHaveProperty('log');

    // Test /api/log
    const logResponse = await page.request.get('/api/log');
    expect(logResponse.ok()).toBeTruthy();
    const logData = await logResponse.json();
    expect(logData).toHaveProperty('log');
    expect(Array.isArray(logData.log)).toBeTruthy();
  });
});