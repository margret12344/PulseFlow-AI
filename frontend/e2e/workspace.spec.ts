import { randomBytes } from 'node:crypto';
import { expect, test, type Page } from '@playwright/test';

const admin = { email: process.env.PULSEFLOW_E2E_ADMIN_EMAIL!, password: process.env.PULSEFLOW_E2E_ADMIN_PASSWORD! };
const suffix = randomBytes(5).toString('hex');
const requester = { name: `Verification Requester ${suffix}`, email: `requester-${suffix}@example.test`, password: randomBytes(24).toString('hex') };
const support = { name: `Verification Support ${suffix}`, email: `support-${suffix}@example.test`, password: randomBytes(24).toString('hex') };

async function signIn(page: Page, user: typeof admin, destination = '/login') {
  await page.goto(destination);
  await expect(page.getByRole('heading', { name: 'Sign in to PulseFlow AI' })).toBeVisible();
  // Keep credentials out of assertion messages and test artifacts.
  try {
    await page.getByLabel('Email address').fill(user.email);
    await page.getByLabel('Password', { exact: true }).fill(user.password);
    await page.getByRole('button', { name: 'Sign in' }).click();
  } catch {
    throw new Error('Could not submit the sign-in form.');
  }
}

async function makeUser(page: Page, user: typeof requester, role: 'requester' | 'support') {
  await page.getByRole('link', { name: 'Create user' }).click();
  await page.getByLabel('Full name').fill(user.name);
  await page.getByLabel('Email address').fill(user.email);
  await page.getByLabel('Role', { exact: true }).selectOption(role);
  if (role === 'support') await page.getByLabel('Department (optional)').selectOption({ label: 'IT Support' });
  try { await page.getByLabel('Initial password').fill(user.password); }
  catch { throw new Error('Could not enter the generated account password.'); }
  await page.getByRole('button', { name: 'Create user' }).click();
  await expect(page.getByRole('row', { name: new RegExp(user.name) })).toBeVisible();
}

async function fitsViewport(page: Page) {
  await expect(page.locator('main')).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(page.viewportSize()!.width);
}

test('real FastAPI: administrator, requester and department support complete the service desk workflow', async ({ browser, baseURL }, info) => {
  const desktop = await browser.newPage({ baseURL, viewport: { width: 1440, height: 950 } });
  const mobile = await browser.newPage({ baseURL, viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  const agent = await browser.newPage({ baseURL, viewport: { width: 900, height: 850 } });
  const exceptions: string[] = [];
  for (const page of [desktop, mobile, agent]) page.on('pageerror', (error) => exceptions.push(error.name));
  const description = `Verification ${suffix}: label printer in Radiology is offline.`;
  const edited = `${description} The print queue shows a paper jam.`;
  let detail = '';
  let ticketRef = '';

  await test.step('administrator: sign in, browse reference data and provision accounts', async () => {
    await signIn(desktop, admin);
    await expect(desktop.getByRole('heading', { name: 'Service desk overview' })).toBeVisible();
    await expect(desktop.getByRole('heading', { name: 'Recent tickets' })).toBeVisible();
    await fitsViewport(desktop);
    await desktop.getByRole('link', { name: 'Reference data' }).click();
    await expect(desktop.getByText('IT Support', { exact: true })).toBeVisible();
    await expect(desktop.getByText('Network', { exact: true })).toBeVisible();
    await expect(desktop.getByText('Radiology', { exact: true })).toBeVisible();
    await desktop.getByRole('link', { name: 'Users', exact: true }).click();
    await makeUser(desktop, requester, 'requester');
    await makeUser(desktop, support, 'support');
  });

  await test.step('requester: mobile sign-in, validate, create, edit, search and filter a ticket', async () => {
    await mobile.goto('/tickets/new');
    await expect(mobile.getByRole('heading', { name: 'Sign in to PulseFlow AI' })).toBeVisible();
    await fitsViewport(mobile);
    await mobile.screenshot({ path: info.outputPath('mobile-login.png') });
    await signIn(mobile, requester, '/tickets/new');
    await expect(mobile.getByRole('heading', { name: 'New ticket' })).toBeVisible();
    await mobile.getByRole('button', { name: 'Submit ticket' }).click();
    await expect(mobile.getByText('Describe the issue before continuing.')).toBeVisible();
    await mobile.getByRole('textbox', { name: 'Issue description' }).fill(description);
    await mobile.getByLabel('Location (optional)').selectOption({ label: 'Radiology' });
    await mobile.getByRole('button', { name: 'Submit ticket' }).click();
    await expect(mobile.getByRole('heading', { name: description })).toBeVisible();
    detail = new URL(mobile.url()).pathname;
    ticketRef = `#${detail.split('/').at(-1)!.slice(0, 8).toUpperCase()}`;
    await expect(mobile.getByRole('button', { name: 'Start work' })).toHaveCount(0);
    await expect(mobile.getByRole('heading', { name: 'AI analysis' })).toHaveCount(0);
    await mobile.getByRole('button', { name: 'Edit ticket' }).click();
    await mobile.getByRole('textbox', { name: 'Issue description' }).fill(edited);
    await mobile.getByRole('button', { name: 'Save changes' }).click();
    await expect(mobile.getByRole('heading', { name: edited })).toBeVisible();
    await mobile.getByRole('button', { name: 'Open menu' }).click();
    const drawer = mobile.getByRole('dialog', { name: 'Workspace navigation' });
    await expect(drawer).toBeVisible();
    await expect(drawer.getByRole('link', { name: 'AI review' })).toHaveCount(0);
    await drawer.getByRole('link', { name: 'Tickets' }).click();
    await expect(drawer).not.toBeVisible();
    await mobile.getByLabel('Search tickets').fill(suffix);
    await mobile.getByRole('button', { name: 'Search', exact: true }).click();
    await mobile.getByLabel('Status', { exact: true }).selectOption('Open');
    await expect(mobile.getByRole('link', { name: edited })).toBeVisible();
    await fitsViewport(mobile);
    await mobile.screenshot({ path: info.outputPath('mobile-tickets.png') });
    await mobile.getByRole('button', { name: 'Clear filters' }).click();
  });

  await test.step('support scope: the unassigned ticket is invisible until an administrator assigns it', async () => {
    await signIn(agent, support);
    await expect(agent.getByRole('heading', { name: 'Support overview' })).toBeVisible();
    await expect(agent.getByText('Working queue: IT Support.')).toBeVisible();
    await agent.getByRole('link', { name: 'Tickets', exact: true }).click();
    await agent.getByLabel('Search tickets').fill(suffix);
    await agent.getByRole('button', { name: 'Search', exact: true }).click();
    await expect(agent.getByText('No matching tickets')).toBeVisible();

    await desktop.getByRole('link', { name: 'Tickets', exact: true }).click();
    await desktop.getByRole('link', { name: edited }).click();
    await desktop.getByLabel('Assign department').selectOption({ label: 'IT Support' });
    await desktop.getByRole('button', { name: 'Assign ticket' }).click();
    await expect(desktop.getByText('Department assignment saved.')).toBeVisible();
    await expect(desktop.getByRole('heading', { name: 'Assignment history' })).toBeVisible();
    await expect(desktop.getByText('Department assigned', { exact: true })).toBeVisible();
    await fitsViewport(desktop);
    await desktop.screenshot({ path: info.outputPath('desktop-assignment.png') });

    await agent.getByRole('button', { name: 'Refresh' }).click();
    await agent.getByRole('link', { name: edited }).click();
    await expect(agent.getByText('Assigned', { exact: true }).first()).toBeVisible();
    await expect(agent.getByRole('button', { name: 'Assign ticket' })).toHaveCount(0);
    await agent.getByRole('button', { name: 'Start work' }).click();
    await expect(agent.getByText('Ticket status updated to In Progress.')).toBeVisible();

    await mobile.getByRole('link', { name: edited }).click();
    await expect(mobile.getByText('In Progress', { exact: true }).first()).toBeVisible();
    await expect(mobile.getByRole('button', { name: 'Edit ticket' })).toHaveCount(0);
  });

  await test.step('support: request AI analysis, review the result, then resolve and close', async () => {
    const panel = agent.getByRole('region', { name: 'AI analysis' });
    const rerun = panel.getByRole('button', { name: /^(Request analysis|Run analysis again)$/ });
    const analysisPath = `${detail}/analysis`;
    const refresh = panel.getByRole('button', { name: 'Refresh' });
    await expect(rerun).toBeVisible();
    // Wait for the creation-triggered result before requesting a second run, so the
    // next persisted analysis is attributable to the explicit request.
    await expect(async () => {
      if (await refresh.isEnabled()) await refresh.click();
      await expect(panel.getByLabel('Decision', { exact: true })).toBeVisible({ timeout: 1500 });
    }).toPass({ timeout: 90_000, intervals: [2000, 3000, 5000] });
    const latest = agent.waitForResponse((response) => response.request().method() === 'GET' && response.url().endsWith(analysisPath) && response.ok());
    await refresh.click();
    const baseline = (await (await latest).json()).id as string;
    const accepted = agent.waitForResponse((response) => response.request().method() === 'POST' && response.url().endsWith(analysisPath));
    const newResult = agent.waitForResponse(async (response) => response.request().method() === 'GET' && response.url().endsWith(analysisPath) && response.ok() && (await response.json()).id !== baseline, { timeout: 120_000 });
    await rerun.click();
    expect((await accepted).status()).toBe(202);
    await newResult;
    await expect(panel.getByLabel('Decision', { exact: true })).toBeVisible();
    await agent.getByRole('link', { name: 'AI review', exact: true }).click();
    await expect(agent.getByRole('heading', { name: 'AI review queue' })).toBeVisible();
    await agent.getByRole('link', { name: `Review ${ticketRef}` }).click();
    await expect(agent).toHaveURL(/#ai-analysis$/);
    await panel.getByLabel('Decision', { exact: true }).selectOption('corrected');
    await panel.getByRole('button', { name: 'Record review' }).click();
    await expect(panel.getByText('Select a category or priority to correct.')).toBeVisible();
    await panel.getByLabel('Corrected category').selectOption({ label: 'Facilities' });
    await panel.getByLabel('Corrected priority').selectOption('High');
    await panel.getByLabel('Review notes (optional)').fill('Verified category and urgency with the service desk.');
    await panel.getByRole('button', { name: 'Record review' }).click();
    await expect(panel.getByText('Review recorded', { exact: true })).toBeVisible();
    await expect(agent.getByRole('region', { name: 'Ticket details' }).getByText('High', { exact: true })).toBeVisible();
    await fitsViewport(agent);
    await agent.screenshot({ path: info.outputPath('tablet-review.png') });
    await agent.getByRole('link', { name: 'AI review', exact: true }).click();
    await expect(agent.getByRole('heading', { name: 'AI review queue' })).toBeVisible();
    await expect(agent.getByRole('button', { name: 'Refresh' })).toBeEnabled();
    await expect(agent.getByRole('link', { name: `Review ${ticketRef}` })).toHaveCount(0);
    await agent.getByRole('link', { name: 'Tickets', exact: true }).click();
    await agent.getByRole('link', { name: edited }).click();
    await agent.getByRole('button', { name: 'Mark resolved' }).click();
    await expect(agent.getByText('Ticket status updated to Resolved.')).toBeVisible();
    await agent.getByRole('button', { name: 'Close ticket' }).click();
    await agent.getByRole('alertdialog').getByRole('button', { name: 'Close ticket' }).click();
    await expect(agent.getByText('Ticket status updated to Closed.')).toBeVisible();
    await expect(agent.getByRole('button', { name: 'Edit ticket' })).toHaveCount(0);
    await expect(rerun).toHaveCount(0);
  });

  await test.step('administrator deactivates and reactivates; requester observes session invalidation and signs out', async () => {
    await desktop.getByRole('link', { name: 'Users', exact: true }).click();
    await desktop.getByRole('button', { name: `Deactivate ${requester.name}` }).click();
    await desktop.getByRole('alertdialog').getByRole('button', { name: 'Deactivate' }).click();
    await expect(desktop.getByRole('button', { name: `Activate ${requester.name}` })).toBeVisible();
    const ended = mobile.getByText('Your session ended. Sign in to continue.');
    await expect(async () => {
      if (await ended.isVisible()) return;
      const refreshActivity = mobile.getByRole('region', { name: 'Ticket activity' }).getByRole('button', { name: 'Refresh' });
      // A focus-triggered request may already be in flight with the prior account state.
      if (await refreshActivity.isEnabled({ timeout: 1500 })) await refreshActivity.click({ timeout: 1500 });
      await expect(ended).toBeVisible({ timeout: 1500 });
    }).toPass({ timeout: 18_000 });
    await signIn(mobile, requester, '/users');
    await expect(mobile.getByRole('alert')).toContainText('incorrect, or your account is inactive');
    await desktop.getByRole('button', { name: `Activate ${requester.name}` }).click();
    await expect(desktop.getByRole('button', { name: `Deactivate ${requester.name}` })).toBeVisible();
    await signIn(mobile, requester, '/users');
    await expect(mobile.getByRole('heading', { name: 'Access restricted' })).toBeVisible();
    await mobile.getByLabel('Account menu').click();
    await mobile.getByRole('button', { name: 'Sign out' }).click();
    await expect(mobile).toHaveURL(/\/login$/);
    expect(await mobile.evaluate(() => [localStorage.length, sessionStorage.length])).toEqual([0, 0]);
  });

  expect(exceptions).toEqual([]);
});
