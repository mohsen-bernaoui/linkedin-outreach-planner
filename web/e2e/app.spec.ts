import { expect, test, type Page } from '@playwright/test';
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

const SAMPLE = process.env.SAMPLE ?? '';
let problems: string[] = [];

test.beforeAll(async ({ request }) => {
  // These tests change data: stop unless every person is one of the made-up ones.
  const people = await (await request.get('/api/people?size=200')).json();
  const made_up = people.total > 0 && people.items.every((p: { url: string }) => p.url.includes('/in/sample-'));
  if (!made_up) throw new Error('This is not the sample database. Start the copy described in the README.');
});

test.beforeEach(({ page }) => {
  problems = [];
  page.on('pageerror', (error) => problems.push(error.message));
  page.on('console', (message) => {
    if (['error', 'warning'].includes(message.type())) problems.push(message.text());
  });
});

test.afterEach(() => {
  expect(problems, 'errors or warnings in the browser console').toEqual([]);
});

const sent = (page: Page, n: number) => expect(page.getByText(`${n} of 30 sent today`)).toBeVisible();
const toast = (page: Page, text: string) => page.locator('[data-sonner-toast]').filter({ hasText: text }).first();

test('mark sent moves the counter, the follow-up is planned, undo takes it back', async ({ page, request }) => {
  await page.goto('/');
  await sent(page, 0);
  const queue = (await (await request.get('/api/today')).json()).queue;
  const [first, second] = queue.filter((m: { action: string }) => m.action === 'first message');
  await page.getByRole('radio', { name: 'Inbox' }).click();
  await page.getByRole('button', { name: first.name }).click();
  await expect(page.getByRole('article')).toContainText(first.name);

  await page.getByRole('button', { name: 'Mark sent' }).click();
  await sent(page, 1);
  const due = await (await request.get('/api/followups?days=30')).json();
  expect(due.find((d: { key: string }) => d.key === first.key)?.kind).toBe('Follow-up 1');

  await page.getByRole('button', { name: second.name }).click();
  await page.getByRole('button', { name: 'Mark sent' }).click();
  await sent(page, 2);
  await toast(page, `Sent to ${second.name}`).getByRole('button', { name: 'Undo' }).click();
  await sent(page, 1);

  await page.goto('/follow-ups');
  await page.getByRole('radio', { name: 'Next 30 days' }).click();
  await expect(page.getByRole('main')).toContainText(first.name);
});

test('keyboard: S skips the person on screen', async ({ page, request }) => {
  await page.goto('/');
  const [first, second] = (await (await request.get('/api/today')).json()).queue;
  await expect(page.getByRole('article')).toContainText(first.name);
  await page.keyboard.press('s');
  await expect(page.getByRole('article')).toContainText(second.name);
});

test('the three looks of Today all show the list', async ({ page }) => {
  await page.goto('/');
  for (const look of ['Checklist', 'Inbox', 'One by one']) {
    await page.getByRole('radio', { name: look }).click();
    await expect(page.getByRole('main')).toContainText('sent today');
  }
});

test('a template edit changes the message, and the original can come back', async ({ page }) => {
  await page.goto('/messages');
  const box = page.getByLabel(/message$/i).first();
  await box.fill('Hello {name}, this is my own line.');
  await page.getByRole('button', { name: 'Save' }).click();
  await expect(page.getByText(/^Hello \S+.*this is my own line\.$/)).toBeVisible();
  await expect(page.getByText('yours')).toBeVisible();
  await page.getByRole('button', { name: 'Back to the original' }).click();
  await expect(page.getByText('yours')).toBeHidden();
});

test('a reminder can be added, seen on Today and finished', async ({ page }) => {
  await page.goto('/reminders');
  await page.getByLabel('New reminder or to-do').fill('Call the sample company');
  await page.getByLabel('Date (optional)').fill(new Date().toLocaleDateString('sv'));
  await page.getByRole('button', { name: 'Add', exact: true }).click();
  await expect(page.getByRole('checkbox', { name: 'Done: Call the sample company' })).toBeVisible();
  await page.goto('/');
  await expect(page.getByRole('link', { name: '1 reminder due' })).toBeVisible();
  await page.goto('/reminders');
  await page.getByRole('checkbox', { name: 'Done: Call the sample company' }).click();
  await expect(toast(page, 'Call the sample company')).toBeVisible();
});

test('a newer export shows what changed and keeps your notes', async ({ page, request }) => {
  test.skip(!SAMPLE, 'set SAMPLE to the sample folder');
  const person = (await (await request.get('/api/people?q=Sample&size=1')).json()).items[0];
  await request.patch(`/api/person?key=${encodeURIComponent(person.key)}`, {
    headers: { 'x-app': 'outreach' },
    data: { notes: 'kept through the import' },
  });
  const zip = readdirSync(join(SAMPLE, 'next')).find((name) => name.endsWith('.zip'))!;
  await page.goto('/data');
  await page.locator('input[type=file]').setInputFiles({ name: zip, mimeType: 'application/zip', buffer: readFileSync(join(SAMPLE, 'next', zip)) });
  await expect(page.getByText('1 new people, 1 job changes').first()).toBeVisible({ timeout: 30_000 });
  const after = await (await request.get(`/api/person?key=${encodeURIComponent(person.key)}`)).json();
  expect(after.notes).toBe('kept through the import');
});

test('search everything opens a person', async ({ page }) => {
  await page.goto('/companies');
  await expect(page.getByRole('heading', { name: 'Companies' })).toBeVisible();
  await page.keyboard.press('Control+k');
  await page.getByRole('dialog').getByRole('combobox').fill('Testperson');
  await page.getByRole('option').filter({ hasText: 'Testperson' }).first().click();
  await expect(page.getByRole('dialog')).toContainText('Testperson');
});

test('a cover letter downloads as one page', async ({ page, request }) => {
  await page.goto('/documents');
  await page.getByRole('button', { name: 'New cover letter' }).click();
  await page.getByLabel('Company', { exact: true }).fill('Sample Company');
  await page.getByLabel('City, country').fill('Lyon, France');
  await page.getByLabel('Role', { exact: true }).fill('Developer');
  await page.getByLabel('Why this company (one sentence)').fill('I like what you build.');
  await page.getByRole('button', { name: 'Make the letter' }).click();
  const link = page.getByRole('link', { name: 'Download PDF' });
  await expect(link).toBeVisible();
  const pdf = (await (await request.get((await link.getAttribute('href'))!)).body()).toString('latin1');
  expect(pdf.match(/\/Type \/Page\b/g)).toHaveLength(1);
});
