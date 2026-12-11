const { test, expect } = require('@playwright/test');

test.beforeEach(async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('#search')).toBeEnabled();
  await page.evaluate(() => document.fonts.ready);
});

test('player search, portrait, forecasts, club link and history', async ({ page }) => {
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.locator('#search').fill('joao gomes');
  await page.locator('#players button').click();
  await expect(page.locator('#identity h2')).toHaveText('Jo\u00e3o Gomes');
  await expect(page.locator('.player-portrait')).toHaveAttribute('src', 'assets/player-placeholder.svg');
  await expect.poll(() => page.locator('.player-portrait').evaluate(img => img.complete && img.naturalWidth > 0)).toBe(true);
  await expect(page.locator('#headline-values')).toContainText('2031');
  await expect(page.locator('#club-crest')).toHaveAttribute('href', /avfc\.co\.uk/);
  await expect(page.locator('#club-crest img')).toBeVisible();
  await page.locator('#table-details summary').click();
  await expect(page.locator('#forecast-table tbody tr')).toHaveCount(5);
  const before = await page.locator('#history').getAttribute('aria-pressed');
  await page.locator('#history').click();
  await expect(page.locator('#history')).toHaveAttribute('aria-pressed', before === 'true' ? 'false' : 'true');
  await page.screenshot({ path: test.info().outputPath('player.png'), fullPage: true });
  expect(errors).toEqual([]);
});

test('filters, empty results, navigation and dialogs', async ({ page }, info) => {
  await page.locator('#league').selectOption({ label: 'La Liga' });
  await page.locator('#position').selectOption('Goalkeeper');
  await expect(page.locator('#players button')).not.toHaveCount(0);
  await page.locator('#search').fill('no-such-player-xyz');
  await expect(page.locator('#players')).toContainText('No players match');
  await page.locator('#reset-filters').click();
  await expect(page.locator('#search')).toHaveValue('');
  if (info.project.name === 'mobile') {
    await page.locator('#menu-toggle').click();
    await expect(page.locator('#menu-toggle')).toHaveAttribute('aria-expanded', 'true');
    await page.locator('#menu-model').click();
    await expect(page.locator('#mobile-menu')).not.toBeVisible();
  } else {
    await page.locator('#model-button').click();
  }
  await expect(page.locator('#model')).toBeVisible();
  await expect(page.locator('#model')).toContainText('Mean absolute error');
  await page.locator('#model .close').click();
  await page.locator('[data-dialog="privacy"]').click();
  await expect(page.locator('#privacy')).toBeVisible();
  await page.locator('#privacy .close').click();
});

test('responsive containment, long names and reduced motion', async ({ page }) => {
  for (const width of [1440, 1024, 768, 390, 320]) {
    await page.setViewportSize({ width, height: 900 });
    await page.locator('#search').fill('kvaratskhelia');
    await page.locator('#players button').click();
    const layout = await page.evaluate(() => ({
      overflow: document.documentElement.scrollWidth > innerWidth,
      chartWidth: document.getElementById('chart').getBoundingClientRect().width,
      portraitWidth: document.querySelector('.player-portrait').getBoundingClientRect().width
    }));
    await expect.poll(async () => page.evaluate(() => {
      if (document.documentElement.scrollWidth <= innerWidth) return [];
      return [...document.querySelectorAll('body *')].filter(el => {
        const box = el.getBoundingClientRect();
        return box.width && box.right > innerWidth + 1 && !el.closest('[hidden], dialog:not([open]), #forecast-table, #players');
      }).map(el => ({ tag: el.tagName, id: el.id, class: el.className, right: el.getBoundingClientRect().right }));
    }), { message: `horizontal overflow at ${width}px` }).toEqual([]);
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), { message: `page width at ${width}px` }).toBe(true);
    expect(layout.chartWidth).toBeGreaterThan(150);
    expect(layout.portraitWidth).toBeGreaterThan(0);
  }
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.locator('#search').fill('joao gomes');
  await page.locator('#players button').click();
  await expect(page.locator('#identity h2')).toBeVisible();
  expect(await page.locator('.profile').evaluate(el => el.getAnimations().length)).toBe(0);
});

test('data failure recovers through retry', async ({ page }) => {
  let failed = false;
  await page.route('**/players.json', route => {
    if (!failed) { failed = true; return route.fulfill({ status: 503, body: 'unavailable' }); }
    return route.continue();
  });
  await page.reload();
  await expect(page.locator('#load-error')).toBeVisible();
  await page.locator('#retry').click();
  await expect(page.locator('#search')).toBeEnabled();
  await expect(page.locator('#load-error')).not.toBeVisible();
});
